import hashlib
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from httpx import Cookies
from sqlalchemy import func, select

from app.core.clock import get_now
from app.core.errors import register_exception_handlers
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.db.session import SessionLocal
from app.models import RefreshToken, User
from app.api.deps import get_current_user_optional, require_admin
from app.services import auth_service


ORIGIN = "http://localhost:5173"
PASSWORD = "password123"


def register(
    client,
    email="alex@example.com",
    username="alex",
    password=PASSWORD,
):
    return client.post(
        "/api/auth/register",
        json={"email": email, "username": username, "password": password},
    )


def login(client, email="alex@example.com", password=PASSWORD):
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
        headers={"Origin": ORIGIN},
    )


def refresh(client, cookie=None, origin=ORIGIN):
    headers = {}
    if origin is not None:
        headers["Origin"] = origin
    if cookie is not None:
        headers["Cookie"] = f"refresh_token={cookie}"
    return client.post("/api/auth/refresh", headers=headers)


def logout(client, cookie=None, origin=ORIGIN):
    headers = {}
    if origin is not None:
        headers["Origin"] = origin
    if cookie is not None:
        headers["Cookie"] = f"refresh_token={cookie}"
    return client.post("/api/auth/logout", headers=headers)


def error_code(response):
    return response.json()["error"]["code"]


@pytest.fixture()
def fake_clock():
    from app.main import app

    state = SimpleNamespace(now=datetime.now(timezone.utc))
    app.dependency_overrides[get_now] = lambda: state.now
    yield state
    app.dependency_overrides.pop(get_now, None)


@pytest.fixture()
def rate_limits():
    from app.core.rate_limit import limiter

    limiter.reset()
    limiter.enabled = True
    yield
    limiter.enabled = False
    limiter.reset()


def test_register_success(client):
    response = register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "alex@example.com"
    assert body["username"] == "alex"
    assert body["role"] == "user"
    assert "password" not in body
    assert "password_hash" not in body

    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.email == "alex@example.com"))
        assert user is not None
        assert verify_password(PASSWORD, user.password_hash)
        assert PASSWORD not in user.password_hash


def test_register_rejects_duplicate_email_case_insensitively(client):
    assert register(client).status_code == 201

    response = register(
        client,
        email="ALEX@example.com",
        username="other",
    )

    assert response.status_code == 409
    assert error_code(response) == "email_taken"


def test_register_rejects_duplicate_username_case_insensitively(client):
    assert register(client, email="one@example.com", username="Alex").status_code == 201

    response = register(client, email="two@example.com", username="alex")

    assert response.status_code == 409
    assert error_code(response) == "username_taken"


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "a@example.com", "username": "user", "password": "short"},
        {
            "email": "a@example.com",
            "username": "user",
            "password": "x" * 129,
        },
        {"email": "not-an-email", "username": "user", "password": PASSWORD},
        {"email": "a@example.com", "username": "ab", "password": PASSWORD},
        {
            "email": "a@example.com",
            "username": "user",
            "password": PASSWORD,
            "role": "admin",
        },
    ],
)
def test_register_validation_errors(client, payload):
    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422
    assert error_code(response) == "validation_error"


def test_login_success_sets_http_only_strict_cookie(client):
    register(client)
    client.cookies.clear()

    response = login(client)

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900
    assert body["user"]["email"] == "alex@example.com"

    set_cookie = response.headers["set-cookie"].lower()
    assert "httponly" in set_cookie
    assert "samesite=strict" in set_cookie
    assert "path=/api/auth" in set_cookie
    assert "max-age=604800" in set_cookie


def test_login_rejects_wrong_password_and_unknown_email_equally(client):
    register(client)
    client.cookies.clear()

    wrong_password = login(client, password="wrong-password")
    unknown_email = login(client, email="unknown@example.com")

    for response in (wrong_password, unknown_email):
        assert response.status_code == 401
        assert error_code(response) == "invalid_credentials"
        assert "set-cookie" not in response.headers


@pytest.mark.parametrize(
    "path, method",
    [
        ("/api/auth/login", "post"),
        ("/api/auth/refresh", "post"),
        ("/api/auth/logout", "post"),
    ],
)
def test_origin_is_required(client, path, method):
    response = getattr(client, method)(path)

    assert response.status_code == 403
    assert error_code(response) == "forbidden_origin"
    assert "set-cookie" not in response.headers
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "path, method",
    [
        ("/api/auth/login", "post"),
        ("/api/auth/refresh", "post"),
        ("/api/auth/logout", "post"),
    ],
)
def test_invalid_origin_is_rejected(client, path, method):
    response = getattr(client, method)(
        path,
        headers={"Origin": "https://evil.example"},
    )

    assert response.status_code == 403
    assert error_code(response) == "forbidden_origin"


def test_register_does_not_require_origin(client):
    response = register(client)

    assert response.status_code == 201
    assert response.headers["cache-control"] == "no-store"


def test_validation_errors_have_no_store_header(client):
    response = client.post("/api/auth/register", json={})

    assert response.status_code == 422
    assert response.headers["cache-control"] == "no-store"
    assert "set-cookie" not in response.headers


def test_refresh_rotates_token_and_cookie(client):
    register(client)
    first = login(client)
    old_cookie = first.cookies["refresh_token"]
    client.cookies.clear()

    response = refresh(client, cookie=old_cookie)

    assert response.status_code == 200
    new_cookie = response.cookies["refresh_token"]
    assert new_cookie != old_cookie
    assert response.json()["access_token"]

    with SessionLocal() as session:
        old_record = session.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash
                == hashlib.sha256(old_cookie.encode()).hexdigest()
            )
        )
        assert old_record.revoked_at is not None


def test_refresh_without_cookie_is_invalid(client):
    response = refresh(client)

    assert response.status_code == 401
    assert error_code(response) == "invalid_refresh_token"
    assert "set-cookie" not in response.headers


def test_refresh_with_invalid_signature_is_invalid(client):
    response = refresh(client, cookie="not.a.valid.jwt")

    assert response.status_code == 401
    assert error_code(response) == "invalid_refresh_token"


def test_refresh_with_access_token_is_invalid(client):
    register(client)
    response = login(client)
    access_token = response.json()["access_token"]
    client.cookies.clear()

    result = refresh(client, cookie=access_token)

    assert result.status_code == 401
    assert error_code(result) == "invalid_refresh_token"


def test_expired_refresh_token_is_invalid(client):
    register(client)
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.email == "alex@example.com"))

    now = datetime.now(timezone.utc)
    expired = create_refresh_token(user.id, uuid.uuid4(), now - timedelta(days=8))

    response = refresh(client, cookie=expired)

    assert response.status_code == 401
    assert error_code(response) == "invalid_refresh_token"


def test_refresh_race_within_grace_does_not_revoke_family(client, fake_clock):
    register(client)
    first = login(client)
    old_cookie = first.cookies["refresh_token"]
    client.cookies.clear()

    first_refresh = refresh(client, cookie=old_cookie)
    new_cookie = first_refresh.cookies["refresh_token"]
    assert first_refresh.status_code == 200
    client.cookies.clear()

    fake_clock.now += timedelta(seconds=1)
    race = refresh(client, cookie=old_cookie)

    assert race.status_code == 401
    assert error_code(race) == "refresh_race"
    assert "set-cookie" not in race.headers

    with SessionLocal() as session:
        family_id = session.scalar(
            select(RefreshToken.family_id).where(
                RefreshToken.token_hash
                == hashlib.sha256(old_cookie.encode()).hexdigest()
            )
        )
        active = session.scalar(
            select(func.count())
            .select_from(RefreshToken)
            .where(
                RefreshToken.family_id == family_id,
                RefreshToken.revoked_at.is_(None),
            )
        )
        assert active == 1

    client.cookies.clear()
    fake_clock.now += timedelta(seconds=1)
    recovered = refresh(client, cookie=new_cookie)
    assert recovered.status_code == 200


def test_reused_refresh_token_outside_grace_revokes_family(client, fake_clock):
    register(client)
    first = login(client)
    old_cookie = first.cookies["refresh_token"]
    client.cookies.clear()

    first_refresh = refresh(client, cookie=old_cookie)
    new_cookie = first_refresh.cookies["refresh_token"]
    client.cookies.clear()

    fake_clock.now += timedelta(seconds=11)
    reused = refresh(client, cookie=old_cookie)

    assert reused.status_code == 401
    assert error_code(reused) == "refresh_token_reused"
    assert "set-cookie" not in reused.headers

    with SessionLocal() as session:
        family_id = session.scalar(
            select(RefreshToken.family_id).where(
                RefreshToken.token_hash
                == hashlib.sha256(old_cookie.encode()).hexdigest()
            )
        )
        active = session.scalar(
            select(func.count())
            .select_from(RefreshToken)
            .where(
                RefreshToken.family_id == family_id,
                RefreshToken.revoked_at.is_(None),
            )
        )
        assert active == 0

    # The newest token was revoked together with the whole family.
    client.cookies.clear()
    assert refresh(client, cookie=new_cookie).status_code == 401


def test_parallel_refresh_only_one_request_wins(client):
    from app.main import app

    register(client)
    login(client)
    cookie = client.cookies["refresh_token"]

    def call_refresh():
        with TestClient(app) as parallel_client:
            return parallel_client.post(
                "/api/auth/refresh",
                headers={
                    "Origin": ORIGIN,
                    "Cookie": f"refresh_token={cookie}",
                },
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: call_refresh(), range(2)))

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [200, 401]

    success = next(response for response in responses if response.status_code == 200)
    failed = next(response for response in responses if response.status_code == 401)
    assert error_code(failed) == "refresh_race"
    assert "set-cookie" not in failed.headers

    success_cookie = success.cookies["refresh_token"]

    # Applying both responses to a cookie jar in either order must keep the
    # successful cookie: an error response never carries Set-Cookie.
    for order in ([success, failed], [failed, success]):
        jar = Cookies()
        for response in order:
            jar.update(response.cookies)
        assert jar["refresh_token"] == success_cookie

    with TestClient(app) as follow_up_client:
        follow_up = follow_up_client.post(
            "/api/auth/refresh",
            headers={
                "Origin": ORIGIN,
                "Cookie": f"refresh_token={jar['refresh_token']}",
            },
        )
    assert follow_up.status_code == 200

    with SessionLocal() as session:
        active = session.scalar(
            select(func.count())
            .select_from(RefreshToken)
            .where(RefreshToken.revoked_at.is_(None))
        )
        assert active == 1


def test_logout_revokes_family_and_clears_cookie(client):
    register(client)
    login(client)

    response = logout(client)

    assert response.status_code == 204
    set_cookie = response.headers["set-cookie"].lower()
    assert "max-age=0" in set_cookie
    assert "path=/api/auth" in set_cookie

    with SessionLocal() as session:
        active = session.scalar(
            select(func.count())
            .select_from(RefreshToken)
            .where(RefreshToken.revoked_at.is_(None))
        )
        assert active == 0


def test_logout_without_cookie_is_idempotent(client):
    first = logout(client)
    second = logout(client)

    assert first.status_code == 204
    assert second.status_code == 204


def test_me_returns_current_user(client):
    register(client)
    response = login(client)
    token = response.json()["access_token"]

    me = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert me.status_code == 200
    assert me.json()["email"] == "alex@example.com"
    assert me.headers["cache-control"] == "no-store"


def test_me_without_token_is_not_authenticated(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert error_code(response) == "not_authenticated"


def test_me_with_invalid_token(client):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-token"},
    )

    assert response.status_code == 401
    assert error_code(response) == "invalid_token"


def test_me_with_expired_token(client):
    register(client)
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.email == "alex@example.com"))

    expired = create_access_token(
        user.id,
        datetime.now(timezone.utc) - timedelta(minutes=20),
    )
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {expired}"},
    )

    assert response.status_code == 401
    assert error_code(response) == "token_expired"


def test_role_is_read_from_database_on_each_request(client):
    register(client)
    response = login(client)
    token = response.json()["access_token"]

    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.email == "alex@example.com"))
        user.role = "admin"
        session.commit()

    me = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert me.json()["role"] == "admin"


def build_dependency_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/admin-only")
    def admin_only(user: User = Depends(require_admin)):
        return {"id": user.id}

    @app.get("/optional")
    def optional(user: User | None = Depends(get_current_user_optional)):
        return {"id": user.id if user else None}

    return app


def test_require_admin_and_optional_user(client):
    register(client, email="user@example.com", username="user")
    register(client, email="admin@example.com", username="admin")

    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.email == "user@example.com"))
        admin = session.scalar(select(User).where(User.email == "admin@example.com"))
        user_token = create_access_token(user.id, datetime.now(timezone.utc))
        admin.role = "admin"
        session.commit()
        admin_token = create_access_token(admin.id, datetime.now(timezone.utc))

    app = build_dependency_app()

    with TestClient(app) as dependency_client:
        user_response = dependency_client.get(
            "/admin-only",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        admin_response = dependency_client.get(
            "/admin-only",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        optional_response = dependency_client.get(
            "/optional",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        guest_response = dependency_client.get(
            "/optional",
            headers={"Authorization": "Bearer bad-token"},
        )

    assert user_response.status_code == 403
    assert error_code(user_response) == "admin_required"
    assert admin_response.status_code == 200
    assert optional_response.json()["id"] is not None
    assert guest_response.json()["id"] is None


def test_login_rate_limit_returns_429_with_retry_after(client, rate_limits):
    for _ in range(10):
        response = login(client, email="missing@example.com")
        assert response.status_code == 401

    response = login(client, email="missing@example.com")

    assert response.status_code == 429
    assert error_code(response) == "rate_limited"
    assert response.headers["Retry-After"]
    assert response.headers["cache-control"] == "no-store"


def test_register_rate_limit_returns_429(client, rate_limits):
    for index in range(5):
        response = register(
            client,
            email=f"user{index}@example.com",
            username=f"user{index}",
        )
        assert response.status_code == 201

    response = register(
        client,
        email="user5@example.com",
        username="user5",
    )

    assert response.status_code == 429
    assert error_code(response) == "rate_limited"

from datetime import date

import pytest
from sqlalchemy import func, select

from app.core.clock import get_today
from app.db.session import SessionLocal
from app.models import Achievement, User, UserAchievement
from tests.factories import make_category


ORIGIN = "http://localhost:5173"
PASSWORD = "password123"
TODAY = date(2030, 1, 10)


@pytest.fixture()
def fixed_today():
    from app.main import app

    app.dependency_overrides[get_today] = lambda: TODAY
    yield TODAY
    app.dependency_overrides.pop(get_today, None)


@pytest.fixture()
def rate_limits():
    from app.core.rate_limit import limiter

    limiter.reset()
    limiter.enabled = True
    yield
    limiter.enabled = False
    limiter.reset()


def register_and_login(client, email="author@example.com", username="author"):
    register = client.post(
        "/api/auth/register",
        json={"email": email, "username": username, "password": PASSWORD},
    )
    assert register.status_code == 201
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": PASSWORD},
        headers={"Origin": ORIGIN},
    )
    assert login.status_code == 200
    return login.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def payload(category_id, title="Интересный вопрос для всех?", options=None):
    return {
        "title": title,
        "category_id": category_id,
        "options": options or ["Первый вариант", "Второй вариант"],
    }


def seed_achievements(session):
    from app.seed.data import ACHIEVEMENTS

    for item in ACHIEVEMENTS:
        session.add(Achievement(**item))
    session.commit()


def test_create_suggestion_success(client, db_session):
    category = make_category(db_session)
    db_session.commit()
    token = register_and_login(client)

    response = client.post(
        "/api/suggestions",
        json=payload(category.id),
        headers=auth(token),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Интересный вопрос для всех?"
    assert body["category"]["id"] == category.id
    assert body["status"] == "pending"
    assert body["moderation_note"] is None
    assert body["question_slug"] is None
    assert [option["position"] for option in body["options"]] == [1, 2]
    assert body["created_at"]


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"title": "Коротко", "options": ["Да", "Нет"]},
        {"title": "x" * 201, "options": ["Да", "Нет"]},
        {"title": "Нормальный вопрос?", "options": ["Один"]},
        {"title": "Нормальный вопрос?", "options": ["1", "2", "3", "4", "5"]},
        {"title": "Нормальный вопрос?", "options": ["", "Второй"]},
        {"title": "Нормальный вопрос?", "options": ["x" * 101, "Второй"]},
        {"title": "Нормальный вопрос?", "options": ["Да", "да"]},
        {"title": "Нормальный вопрос?", "options": ["Да", "Нет"], "extra": 1},
    ],
)
def test_create_suggestion_validation(client, db_session, bad_payload):
    category = make_category(db_session)
    db_session.commit()
    token = register_and_login(client)
    body = {"category_id": category.id, **bad_payload}

    response = client.post(
        "/api/suggestions",
        json=body,
        headers=auth(token),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_create_suggestion_rejects_unknown_category(client, db_session):
    token = register_and_login(client)

    response = client.post(
        "/api/suggestions",
        json=payload(999999),
        headers=auth(token),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "category_not_found"


def test_suggestions_are_visible_only_to_author(client, db_session):
    category = make_category(db_session)
    db_session.commit()
    author_token = register_and_login(client)
    assert client.post(
        "/api/suggestions",
        json=payload(category.id),
        headers=auth(author_token),
    ).status_code == 201

    other_token = register_and_login(client, email="other@example.com", username="other")
    response = client.get("/api/suggestions/me", headers=auth(other_token))

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


def test_suggestion_pagination(client, db_session):
    category = make_category(db_session)
    db_session.commit()
    token = register_and_login(client)

    for index in range(3):
        response = client.post(
            "/api/suggestions",
            json=payload(category.id, title=f"Предложение номер {index}?"),
            headers=auth(token),
        )
        assert response.status_code == 201

    page = client.get(
        "/api/suggestions/me",
        params={"page": 1, "page_size": 2},
        headers=auth(token),
    )

    assert page.status_code == 200
    assert page.json()["total"] == 3
    assert page.json()["total_pages"] == 2
    assert len(page.json()["items"]) == 2


def test_suggestion_rate_limit(client, db_session, rate_limits):
    category = make_category(db_session)
    db_session.commit()
    token = register_and_login(client)

    for index in range(5):
        response = client.post(
            "/api/suggestions",
            json=payload(category.id, title=f"Лимит вопрос номер {index}?"),
            headers=auth(token),
        )
        assert response.status_code == 201

    response = client.post(
        "/api/suggestions",
        json=payload(category.id, title="Шестой вопрос сверх лимита?"),
        headers=auth(token),
    )

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"


def test_suggestions_5_achievement_is_granted_once(client, db_session):
    seed_achievements(db_session)
    category = make_category(db_session)
    db_session.commit()
    token = register_and_login(client)

    for index in range(5):
        response = client.post(
            "/api/suggestions",
            json=payload(category.id, title=f"Пятое достижение {index}?"),
            headers=auth(token),
        )
        assert response.status_code == 201

    user = db_session.scalar(select(User).where(User.email == "author@example.com"))
    achievements = client.get(
        "/api/users/me/achievements",
        headers=auth(token),
    )
    suggestions_5 = next(
        item for item in achievements.json() if item["code"] == "suggestions_5"
    )
    assert suggestions_5["earned"] is True

    with SessionLocal() as session:
        count = session.scalar(
            select(func.count())
            .select_from(UserAchievement)
            .where(UserAchievement.user_id == user.id)
        )
        assert count == 1


def test_suggestions_require_authentication(client, db_session):
    category = make_category(db_session)
    db_session.commit()

    create = client.post("/api/suggestions", json=payload(category.id))
    listing = client.get("/api/suggestions/me")

    assert create.status_code == 401
    assert listing.status_code == 401

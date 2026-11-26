from datetime import date

import pytest

from app.core.clock import get_today
from tests.factories import make_category, make_question


ORIGIN = "http://localhost:5173"
PASSWORD = "password123"
TODAY = date(2030, 1, 10)


@pytest.fixture()
def fixed_today():
    from app.main import app

    app.dependency_overrides[get_today] = lambda: TODAY
    yield TODAY
    app.dependency_overrides.pop(get_today, None)


def register_and_login(client, email="feedback@example.com", username="feedback"):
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
    return login.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def create_question(db_session):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-feedback",
        status="published",
        publish_date=TODAY,
        options=("Первый", "Второй"),
    )
    db_session.commit()
    return question


def vote(client, question, token):
    return client.post(
        f"/api/questions/{question.id}/vote",
        json={"option_id": question.options[0].id},
        headers=auth(token),
    )


def test_feedback_after_vote_and_get_me(client, db_session, fixed_today):
    question = create_question(db_session)
    token = register_and_login(client)
    assert vote(client, question, token).status_code == 201

    before = client.get(
        f"/api/questions/{question.id}/feedback/me",
        headers=auth(token),
    )
    assert before.status_code == 404
    assert before.json()["error"]["code"] == "feedback_not_found"

    created = client.post(
        f"/api/questions/{question.id}/feedback",
        json={"rating": 5, "is_clear": True, "comment": "Очень понятно"},
        headers=auth(token),
    )

    assert created.status_code == 201
    body = created.json()
    assert body["rating"] == 5
    assert body["is_clear"] is True
    assert body["comment"] == "Очень понятно"
    assert body["question_id"] == question.id

    mine = client.get(
        f"/api/questions/{question.id}/feedback/me",
        headers=auth(token),
    )
    assert mine.status_code == 200
    assert mine.json()["rating"] == 5


def test_feedback_requires_vote(client, db_session, fixed_today):
    question = create_question(db_session)
    token = register_and_login(client)

    response = client.post(
        f"/api/questions/{question.id}/feedback",
        json={"rating": 4, "is_clear": True},
        headers=auth(token),
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "vote_required"


def test_duplicate_feedback_is_rejected(client, db_session, fixed_today):
    question = create_question(db_session)
    token = register_and_login(client)
    vote(client, question, token)
    body = {"rating": 4, "is_clear": True}

    assert client.post(
        f"/api/questions/{question.id}/feedback",
        json=body,
        headers=auth(token),
    ).status_code == 201
    duplicate = client.post(
        f"/api/questions/{question.id}/feedback",
        json={"rating": 3, "is_clear": False},
        headers=auth(token),
    )

    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "feedback_exists"


@pytest.mark.parametrize("rating", [0, 6])
def test_feedback_rating_is_validated(client, db_session, fixed_today, rating):
    question = create_question(db_session)
    token = register_and_login(client)
    vote(client, question, token)

    response = client.post(
        f"/api/questions/{question.id}/feedback",
        json={"rating": rating, "is_clear": True},
        headers=auth(token),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_feedback_comment_length_and_extra_fields(client, db_session, fixed_today):
    question = create_question(db_session)
    token = register_and_login(client)
    vote(client, question, token)

    too_long = client.post(
        f"/api/questions/{question.id}/feedback",
        json={"rating": 4, "is_clear": True, "comment": "x" * 501},
        headers=auth(token),
    )
    extra = client.post(
        f"/api/questions/{question.id}/feedback",
        json={"rating": 4, "is_clear": True, "extra": 1},
        headers=auth(token),
    )

    assert too_long.status_code == 422
    assert extra.status_code == 422


def test_feedback_for_missing_question_returns_404(client, fixed_today):
    token = register_and_login(client)

    response = client.post(
        "/api/questions/999999/feedback",
        json={"rating": 4, "is_clear": True},
        headers=auth(token),
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "question_not_found"


def test_feedback_requires_authentication(client, db_session, fixed_today):
    question = create_question(db_session)

    response = client.post(
        f"/api/questions/{question.id}/feedback",
        json={"rating": 4, "is_clear": True},
    )

    assert response.status_code == 401

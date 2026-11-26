from concurrent.futures import ThreadPoolExecutor
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.clock import get_today
from app.db.session import SessionLocal
from app.models import Vote
from tests.factories import make_category, make_question, make_user, make_vote


ORIGIN = "http://localhost:5173"
PASSWORD = "password123"


def register_and_login(client, email="voter@example.com", username="voter"):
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


@pytest.fixture()
def fixed_today():
    from app.main import app

    day = date(2030, 1, 1)
    app.dependency_overrides[get_today] = lambda: day
    yield day
    app.dependency_overrides.pop(get_today, None)


def create_today_question(db_session, today, options=("Первый", "Второй", "Третий")):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-today",
        status="published",
        publish_date=today,
        options=options,
    )
    db_session.commit()
    return question


def test_guest_cannot_vote_and_does_not_see_today_results(client, db_session, fixed_today):
    question = create_today_question(db_session, fixed_today)

    today_response = client.get("/api/questions/today")
    assert today_response.status_code == 200
    body = today_response.json()
    assert body["has_voted"] is False
    assert body["results_visible"] is False
    assert body["results"] is None
    assert len(body["options"]) == 3

    results = client.get(f"/api/questions/{question.id}/results")
    assert results.status_code == 403
    assert results.json()["error"]["code"] == "results_hidden"

    vote = client.post(
        f"/api/questions/{question.id}/vote",
        json={"option_id": question.options[0].id},
    )
    assert vote.status_code == 401
    assert vote.json()["error"]["code"] == "not_authenticated"


def test_user_votes_once_and_sees_results(client, db_session, fixed_today):
    question = create_today_question(db_session, fixed_today)
    token = register_and_login(client)
    option_id = question.options[0].id

    vote = client.post(
        f"/api/questions/{question.id}/vote",
        json={"option_id": option_id},
        headers=auth(token),
    )

    assert vote.status_code == 201
    body = vote.json()
    assert body["question_id"] == question.id
    assert body["option_id"] == option_id
    assert body["results"]["total_votes"] == 1
    assert body["results"]["user_option_id"] == option_id
    assert body["results"]["user_choice_is_leading"] is True
    assert sum(option["percent"] for option in body["results"]["options"]) == 100

    today_response = client.get("/api/questions/today", headers=auth(token))
    assert today_response.json()["has_voted"] is True
    assert today_response.json()["results_visible"] is True

    results = client.get(
        f"/api/questions/{question.id}/results",
        headers=auth(token),
    )
    assert results.status_code == 200
    assert results.json()["total_votes"] == 1
    assert results.json()["user_option_id"] == option_id

    duplicate = client.post(
        f"/api/questions/{question.id}/vote",
        json={"option_id": option_id},
        headers=auth(token),
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "already_voted"


def test_vote_rejects_invalid_and_foreign_options(client, db_session, fixed_today):
    question = create_today_question(db_session, fixed_today)
    other = make_question(
        db_session,
        question.category,
        slug="q-other",
        status="published",
        publish_date=date(2029, 12, 31),
        options=("Другой",),
    )
    db_session.commit()
    token = register_and_login(client)

    invalid = client.post(
        f"/api/questions/{question.id}/vote",
        json={"option_id": 999999},
        headers=auth(token),
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "invalid_option"

    foreign = client.post(
        f"/api/questions/{question.id}/vote",
        json={"option_id": other.options[0].id},
        headers=auth(token),
    )
    assert foreign.status_code == 422
    assert foreign.json()["error"]["code"] == "invalid_option"


def test_vote_on_closed_question_returns_409(client, db_session, fixed_today):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-past",
        status="published",
        publish_date=date(2029, 12, 31),
    )
    db_session.commit()
    token = register_and_login(client)

    response = client.post(
        f"/api/questions/{question.id}/vote",
        json={"option_id": question.options[0].id},
        headers=auth(token),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "voting_closed"


def test_draft_future_and_archived_questions_are_hidden(client, db_session, fixed_today):
    category = make_category(db_session)
    draft = make_question(db_session, category, slug="q-draft")
    future = make_question(
        db_session,
        category,
        slug="q-future",
        status="published",
        publish_date=date(2030, 1, 2),
    )
    archived = make_question(
        db_session,
        category,
        slug="q-archived",
        status="archived",
        publish_date=date(2029, 12, 31),
    )
    db_session.commit()

    for slug in (draft.slug, future.slug, archived.slug):
        response = client.get(f"/api/questions/{slug}")
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "question_not_found"


def test_closed_question_results_are_public(client, db_session, fixed_today):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-closed",
        status="published",
        publish_date=date(2029, 12, 31),
        options=("Первый", "Второй"),
    )
    other_user = make_user(db_session, email="other@example.com", username="other")
    make_vote(db_session, other_user, question, question.options[0])
    db_session.commit()

    response = client.get(f"/api/questions/{question.slug}")

    assert response.status_code == 200
    body = response.json()
    assert body["voting_state"] == "closed"
    assert body["results_visible"] is True
    assert body["results"]["total_votes"] == 1
    assert body["results"]["user_option_id"] is None

    results = client.get(f"/api/questions/{question.id}/results")
    assert results.status_code == 200
    assert results.json()["total_votes"] == 1


def test_vote_on_nonexistent_question_returns_404(client, fixed_today):
    token = register_and_login(client)

    response = client.post(
        "/api/questions/999999/vote",
        json={"option_id": 1},
        headers=auth(token),
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "question_not_found"


def test_zero_vote_results_are_public_for_closed_question(client, db_session, fixed_today):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-zero",
        status="published",
        publish_date=date(2029, 12, 31),
    )
    db_session.commit()

    results = client.get(f"/api/questions/{question.id}/results")

    assert results.status_code == 200
    body = results.json()
    assert body["total_votes"] == 0
    assert all(option["percent"] == 0 for option in body["options"])
    assert body["leader_option_ids"] == []


def test_no_question_today_returns_404(client, fixed_today):
    response = client.get("/api/questions/today")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "no_question_today"


def test_today_route_is_not_shadowed_by_slug_route(client, db_session, fixed_today):
    create_today_question(db_session, fixed_today)

    response = client.get("/api/questions/today")

    assert response.status_code == 200
    assert response.json()["slug"] == "q-today"


def test_parallel_votes_from_one_user_create_exactly_one_vote(
    client,
    db_session,
    fixed_today,
):
    from app.main import app

    question = create_today_question(db_session, fixed_today, options=("Да", "Нет"))
    token = register_and_login(client)
    option_id = question.options[0].id

    def cast_vote():
        with TestClient(app) as parallel_client:
            return parallel_client.post(
                f"/api/questions/{question.id}/vote",
                json={"option_id": option_id},
                headers=auth(token),
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: cast_vote(), range(2)))

    assert sorted(response.status_code for response in responses) == [201, 409]
    failed = next(response for response in responses if response.status_code == 409)
    assert failed.json()["error"]["code"] == "already_voted"

    with SessionLocal() as session:
        count = session.scalar(
            select(func.count())
            .select_from(Vote)
            .where(Vote.question_id == question.id)
        )
        assert count == 1

import logging
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from sqlalchemy import func, select

from app.core.clock import get_today
from app.db.session import SessionLocal
from app.models import Achievement, User, UserAchievement
from app.services import achievement_service
from tests.factories import make_category, make_question, make_user, make_vote


ORIGIN = "http://localhost:5173"
PASSWORD = "password123"
TODAY = date(2030, 1, 10)


@pytest.fixture()
def fixed_today():
    from app.main import app

    app.dependency_overrides[get_today] = lambda: TODAY
    yield TODAY
    app.dependency_overrides.pop(get_today, None)


def register_and_login(client, email="profile@example.com", username="profile"):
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


def seed_achievements(session):
    from app.seed.data import ACHIEVEMENTS

    for item in ACHIEVEMENTS:
        session.add(Achievement(**item))
    session.commit()


def find_user(session, email):
    return session.scalar(select(User).where(User.email == email))


def test_stats_include_streak_misses_and_against_majority(
    client,
    db_session,
    fixed_today,
):
    token = register_and_login(client)
    user = find_user(db_session, "profile@example.com")
    user.created_at = datetime(2030, 1, 7, 10, tzinfo=timezone.utc)
    db_session.commit()

    category = make_category(db_session)
    questions = {}

    for offset in (-3, -2, -1, 0):
        questions[offset] = make_question(
            db_session,
            category,
            slug=f"q-profile-{offset}",
            status="published",
            publish_date=TODAY + timedelta(days=offset),
            options=("Первый", "Второй"),
        )

    make_vote(db_session, user, questions[-3], questions[-3].options[1])
    make_vote(db_session, user, questions[-2], questions[-2].options[0])
    make_vote(db_session, user, questions[-1], questions[-1].options[0])

    for index in range(2):
        other = make_user(
            db_session,
            email=f"other{index}@example.com",
            username=f"other{index}",
        )
        make_vote(db_session, other, questions[-3], questions[-3].options[0])

    db_session.commit()

    stats = client.get("/api/users/me/stats", headers=auth(token))
    history = client.get(
        "/api/users/me/votes",
        params={"page": 1, "page_size": 2},
        headers=auth(token),
    )

    assert stats.status_code == 200
    body = stats.json()
    assert body["total_votes"] == 3
    assert body["current_streak"] == 3
    assert body["longest_streak"] == 3
    assert body["missed_questions"] == 0
    assert body["today_status"] == "pending"
    assert body["against_majority_count"] == 1
    assert body["against_majority_share"] == pytest.approx(1 / 3)

    assert history.status_code == 200
    assert history.json()["total"] == 3
    assert history.json()["total_pages"] == 2
    assert len(history.json()["items"]) == 2


def test_stats_with_no_completed_votes_have_null_share(
    client,
    db_session,
    fixed_today,
):
    token = register_and_login(client, email="today@example.com", username="todayuser")
    user = find_user(db_session, "today@example.com")

    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-today-only",
        status="published",
        publish_date=TODAY,
    )
    make_vote(db_session, user, question, question.options[0])
    db_session.commit()

    stats = client.get("/api/users/me/stats", headers=auth(token))

    assert stats.status_code == 200
    assert stats.json()["against_majority_share"] is None
    assert stats.json()["today_status"] == "voted"


def test_archived_questions_are_excluded_from_stats_and_history(
    client,
    db_session,
    fixed_today,
):
    token = register_and_login(client, email="arch@example.com", username="archuser")
    user = find_user(db_session, "arch@example.com")

    category = make_category(db_session)
    published = make_question(
        db_session,
        category,
        slug="q-visible",
        status="published",
        publish_date=TODAY - timedelta(days=1),
    )
    archived = make_question(
        db_session,
        category,
        slug="q-archived",
        status="archived",
        publish_date=TODAY - timedelta(days=2),
    )
    make_vote(db_session, user, published, published.options[0])
    make_vote(db_session, user, archived, archived.options[0])
    db_session.commit()

    stats = client.get("/api/users/me/stats", headers=auth(token))
    history = client.get("/api/users/me/votes", headers=auth(token))

    assert stats.json()["total_votes"] == 1
    assert history.json()["total"] == 1
    assert history.json()["items"][0]["question_id"] == published.id


def test_vote_history_pagination_and_results(client, db_session, fixed_today):
    token = register_and_login(client, email="history@example.com", username="historyuser")
    user = find_user(db_session, "history@example.com")

    category = make_category(db_session)

    for offset in (-3, -2, -1, 0):
        question = make_question(
            db_session,
            category,
            slug=f"q-history-{offset}",
            status="published",
            publish_date=TODAY + timedelta(days=offset),
            options=("Первый", "Второй"),
        )
        make_vote(db_session, user, question, question.options[0])

    db_session.commit()

    first = client.get(
        "/api/users/me/votes",
        params={"page": 1, "page_size": 2},
        headers=auth(token),
    )
    second = client.get(
        "/api/users/me/votes",
        params={"page": 2, "page_size": 2},
        headers=auth(token),
    )

    assert first.status_code == 200
    assert first.json()["total"] == 4
    assert first.json()["total_pages"] == 2
    assert len(first.json()["items"]) == 2
    assert first.json()["items"][0]["result"] == "pending"
    assert all(
        item["result"] in {"pending", "with_majority", "against_majority"}
        for item in first.json()["items"]
    )
    assert len(second.json()["items"]) == 2


def test_new_achievements_are_returned_after_first_vote_and_granted_once(
    client,
    db_session,
    fixed_today,
):
    seed_achievements(db_session)
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-achievement",
        status="published",
        publish_date=TODAY,
    )
    db_session.commit()
    token = register_and_login(client, email="ach@example.com", username="achuser")

    vote = client.post(
        f"/api/questions/{question.id}/vote",
        json={"option_id": question.options[0].id},
        headers=auth(token),
    )

    assert vote.status_code == 201
    codes = {item["code"] for item in vote.json()["new_achievements"]}
    assert "first_vote" in codes

    achievements = client.get(
        "/api/users/me/achievements",
        headers=auth(token),
    )
    assert achievements.status_code == 200
    first_vote = next(
        item for item in achievements.json() if item["code"] == "first_vote"
    )
    assert first_vote["earned"] is True
    assert first_vote["earned_at"] is not None
    assert len(achievements.json()) == 6

    user = find_user(db_session, "ach@example.com")
    with SessionLocal() as session:
        count = session.scalar(
            select(func.count())
            .select_from(UserAchievement)
            .where(UserAchievement.user_id == user.id)
        )
        assert count == 1


def test_vote_with_empty_achievement_catalogue_does_not_fail(
    client,
    db_session,
    fixed_today,
):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-no-catalogue",
        status="published",
        publish_date=TODAY,
    )
    db_session.commit()
    assert db_session.scalar(select(func.count()).select_from(Achievement)) == 0
    token = register_and_login(client, email="nocat@example.com", username="nocat")

    with patch.object(achievement_service.logger, "warning") as warning:
        vote = client.post(
            f"/api/questions/{question.id}/vote",
            json={"option_id": question.options[0].id},
            headers=auth(token),
        )

    assert vote.status_code == 201
    assert vote.json()["new_achievements"] == []
    warning.assert_called_once()


def test_profile_endpoints_require_authentication(client):
    for path in (
        "/api/users/me/stats",
        "/api/users/me/votes",
        "/api/users/me/achievements",
    ):
        response = client.get(path)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "not_authenticated"

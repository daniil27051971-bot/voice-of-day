from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Achievement, User, UserAchievement
from app.services import achievement_service, stats_service
from tests.factories import make_category, make_question, make_user, make_vote


TODAY = date(2030, 6, 1)


def seed_achievements(session):
    from app.seed.data import ACHIEVEMENTS

    for item in ACHIEVEMENTS:
        session.add(Achievement(**item))
    session.commit()


def create_user(session):
    user = make_user(session, email="rules@example.com", username="rulesuser")
    user.created_at = datetime(2029, 1, 1, tzinfo=timezone.utc)
    session.commit()
    return user


def evaluate(session, user):
    metrics = stats_service.compute_metrics(session, user, TODAY)
    return achievement_service.evaluate_achievements(
        session,
        user.id,
        TODAY,
        metrics=metrics,
    )


def test_votes_100_streak_7_and_streak_30_are_granted(db_session):
    seed_achievements(db_session)
    user = create_user(db_session)
    category = make_category(db_session)

    for offset in range(-99, 1):
        question = make_question(
            db_session,
            category,
            slug=f"q-rule-{offset}",
            status="published",
            publish_date=TODAY + timedelta(days=offset),
        )
        make_vote(db_session, user, question, question.options[0])

    db_session.commit()
    granted = {achievement.code for achievement in evaluate(db_session, user)}
    db_session.commit()

    assert {"first_vote", "votes_100", "streak_7", "streak_30"} <= granted

    second_run = evaluate(db_session, user)
    assert second_run == []


def test_against_majority_10_counts_only_completed_questions(db_session):
    seed_achievements(db_session)
    user = create_user(db_session)
    category = make_category(db_session)

    users = [
        make_user(db_session, email=f"leader{index}@example.com", username=f"leader{index}")
        for index in range(2)
    ]

    for offset in range(-9, 0):
        question = make_question(
            db_session,
            category,
            slug=f"q-against-{offset}",
            status="published",
            publish_date=TODAY + timedelta(days=offset),
            options=("Лидер", "Меньшинство"),
        )
        make_vote(db_session, user, question, question.options[1])
        for leader_user in users:
            make_vote(db_session, leader_user, question, question.options[0])

    today_question = make_question(
        db_session,
        category,
        slug="q-against-today",
        status="published",
        publish_date=TODAY,
        options=("Лидер", "Меньшинство"),
    )
    make_vote(db_session, user, today_question, today_question.options[1])
    db_session.commit()

    granted = {achievement.code for achievement in evaluate(db_session, user)}
    db_session.commit()

    assert "against_majority_10" not in granted

    tenth = make_question(
        db_session,
        category,
        slug="q-against-tenth",
        status="published",
        publish_date=TODAY - timedelta(days=10),
        options=("Лидер", "Меньшинство"),
    )
    make_vote(db_session, user, tenth, tenth.options[1])
    for leader_user in users:
        make_vote(db_session, leader_user, tenth, tenth.options[0])
    db_session.commit()

    granted = {achievement.code for achievement in evaluate(db_session, user)}
    db_session.commit()

    assert "against_majority_10" in granted


def test_lazy_evaluation_grants_achievement_on_stats_read(client, db_session):
    seed_achievements(db_session)
    user = make_user(db_session, email="lazy@example.com", username="lazyuser")
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-lazy",
        status="published",
        publish_date=TODAY,
    )
    make_vote(db_session, user, question, question.options[0])
    db_session.commit()

    login = client.post(
        "/api/auth/login",
        json={"email": "lazy@example.com", "password": "password123"},
        headers={"Origin": "http://localhost:5173"},
    )
    # The factory password hash is not a real Argon2 hash, so log in via a
    # freshly registered account instead.
    assert login.status_code == 401

    from app.core.security import hash_password

    user.password_hash = hash_password("password123")
    db_session.commit()

    login = client.post(
        "/api/auth/login",
        json={"email": "lazy@example.com", "password": "password123"},
        headers={"Origin": "http://localhost:5173"},
    )
    token = login.json()["access_token"]

    from app.core.clock import get_today
    from app.main import app

    app.dependency_overrides[get_today] = lambda: TODAY
    try:
        stats = client.get(
            "/api/users/me/stats",
            headers={"Authorization": f"Bearer {token}"},
        )
    finally:
        app.dependency_overrides.pop(get_today, None)

    assert stats.status_code == 200
    earned = db_session.scalar(
        select(UserAchievement)
        .join(Achievement, UserAchievement.achievement_id == Achievement.id)
        .where(
            UserAchievement.user_id == user.id,
            Achievement.code == "first_vote",
        )
    )
    assert earned is not None

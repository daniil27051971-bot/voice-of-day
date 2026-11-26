from datetime import date

import pytest
from sqlalchemy import func, select

from app import cli
from app.core.config import settings
from app.models import Question, User, Vote
from app.seed.demo import seed_demo
from app.seed.runner import SeedForbiddenError
from tests.factories import make_category, make_question


TODAY = date(2030, 1, 10)
PASSWORD = "demo-password-123"


def create_completed_questions(session, count=3):
    category = make_category(session)
    questions = []

    for index in range(count):
        questions.append(
            make_question(
                session,
                category,
                slug=f"q-demo-{index}",
                status="published",
                publish_date=date(2030, 1, 1 + index),
                options=("Первый", "Второй", "Третий"),
            )
        )

    session.commit()
    return questions


def test_seed_demo_creates_users_and_deterministic_votes(db_session):
    questions = create_completed_questions(db_session)

    stats = seed_demo(db_session, TODAY, "test", PASSWORD)
    db_session.commit()

    assert stats["users"] == 25
    assert stats["votes"] > 0
    assert db_session.scalar(select(func.count()).select_from(User)) == 25

    demo1 = db_session.scalar(select(User).where(User.email == "demo1@example.com"))
    demo1_questions = db_session.scalar(
        select(func.count())
        .select_from(Vote)
        .where(Vote.user_id == demo1.id)
    )
    assert demo1_questions == len(questions)


def test_seed_demo_is_repeatable(db_session):
    create_completed_questions(db_session)
    seed_demo(db_session, TODAY, "test", PASSWORD)
    db_session.commit()
    total_votes = db_session.scalar(select(func.count()).select_from(Vote))

    stats = seed_demo(db_session, TODAY, "test", PASSWORD)
    db_session.commit()

    assert stats["users"] == 0
    assert stats["votes"] == 0
    assert db_session.scalar(select(func.count()).select_from(User)) == 25
    assert db_session.scalar(select(func.count()).select_from(Vote)) == total_votes


def test_seed_demo_is_forbidden_in_production(db_session):
    with pytest.raises(SeedForbiddenError):
        seed_demo(db_session, TODAY, "production", PASSWORD)

    assert db_session.scalar(select(func.count()).select_from(User)) == 0


def test_seed_demo_requires_password(db_session):
    with pytest.raises(SeedForbiddenError):
        seed_demo(db_session, TODAY, "test", None)


def test_cli_seed_demo_is_forbidden_in_production(
    db_session,
    monkeypatch,
    capsys,
):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "demo_password", PASSWORD)

    exit_code = cli.main(["seed-demo"])

    assert exit_code == 1
    assert db_session.scalar(select(func.count()).select_from(User)) == 0
    assert "production" in capsys.readouterr().err


def test_cli_seed_demo_creates_demo_data_in_dev(db_session, monkeypatch):
    create_completed_questions(db_session)
    monkeypatch.setattr(settings, "demo_password", PASSWORD)
    monkeypatch.setattr(cli, "today_utc", lambda: TODAY)

    exit_code = cli.main(["seed-demo"])

    assert exit_code == 0
    assert db_session.scalar(select(func.count()).select_from(User)) == 25
    assert db_session.scalar(select(func.count()).select_from(Question)) == 3
    assert db_session.scalar(select(func.count()).select_from(Vote)) > 0

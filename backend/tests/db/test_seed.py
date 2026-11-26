from datetime import date, timedelta

import pytest
from sqlalchemy import func, select

from app.models import Achievement, Category, Option, Question
from app.seed.runner import SeedForbiddenError, seed_all, seed_reference
from tests.factories import make_category, make_question


TODAY = date(2030, 1, 1)


def count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_seed_creates_categories_achievements_and_questions(db_session):
    stats = seed_all(db_session, TODAY, "test")
    db_session.commit()

    assert count(db_session, Category) == 6
    assert count(db_session, Achievement) == 6
    assert count(db_session, Question) == 62
    assert stats["questions"] == 62

    option_counts = db_session.execute(
        select(Question.id, func.count(Option.id))
        .select_from(Question)
        .join(Option)
        .group_by(Question.id)
    ).all()
    assert all(2 <= option_count <= 4 for _, option_count in option_counts)

    dates = db_session.scalars(select(Question.publish_date)).all()
    assert min(dates) == TODAY - timedelta(days=59)
    assert max(dates) == TODAY + timedelta(days=2)


def test_seed_is_idempotent(db_session):
    seed_all(db_session, TODAY, "test")
    db_session.commit()

    stats = seed_all(db_session, TODAY, "test")
    db_session.commit()

    assert stats["questions"] == 0
    assert count(db_session, Category) == 6
    assert count(db_session, Achievement) == 6
    assert count(db_session, Question) == 62


def test_seed_is_forbidden_in_production(db_session):
    with pytest.raises(SeedForbiddenError):
        seed_all(db_session, TODAY, "production")

    assert count(db_session, Category) == 0
    assert count(db_session, Achievement) == 0
    assert count(db_session, Question) == 0


def test_seed_skips_a_date_taken_by_another_question(db_session):
    category = make_category(db_session)
    make_question(
        db_session,
        category,
        slug="q-occupied",
        status="published",
        publish_date=TODAY,
    )
    db_session.commit()

    stats = seed_all(db_session, TODAY, "test")
    db_session.commit()

    assert stats["questions"] == 61
    assert count(db_session, Question) == 62
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(Question)
            .where(Question.publish_date == TODAY)
        )
        == 1
    )


def test_seed_reference_creates_six_achievements_and_is_repeatable(db_session):
    first = seed_reference(db_session)
    db_session.commit()
    second = seed_reference(db_session)
    db_session.commit()

    assert first["achievements"] == 6
    assert second["achievements"] == 0
    assert count(db_session, Achievement) == 6
    assert count(db_session, Question) == 0

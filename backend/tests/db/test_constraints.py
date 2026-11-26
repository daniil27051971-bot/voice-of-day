from datetime import date, datetime, timedelta, timezone
import uuid

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.models import (
    Achievement,
    Category,
    Feedback,
    Option,
    Question,
    RefreshToken,
    Suggestion,
    User,
    UserAchievement,
    Vote,
)
from tests.factories import make_category, make_question, make_user, make_vote


def test_duplicate_vote_is_rejected(db_session):
    user = make_user(db_session)
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        status="published",
        publish_date=date(2030, 1, 1),
    )
    make_vote(db_session, user, question, question.options[0])
    db_session.commit()

    duplicate = Vote(
        user_id=user.id,
        question_id=question.id,
        option_id=question.options[0].id,
    )
    db_session.add(duplicate)

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_vote_for_option_of_another_question_is_rejected(db_session):
    user = make_user(db_session)
    category = make_category(db_session)
    first = make_question(
        db_session,
        category,
        slug="q-first",
        status="published",
        publish_date=date(2030, 1, 1),
    )
    second = make_question(
        db_session,
        category,
        slug="q-second",
        status="published",
        publish_date=date(2030, 1, 2),
    )
    db_session.commit()

    foreign_option = Vote(
        user_id=user.id,
        question_id=first.id,
        option_id=second.options[0].id,
    )
    db_session.add(foreign_option)

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_options_accept_positions_one_to_four(db_session):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        options=("Один", "Два", "Три", "Четыре"),
    )
    db_session.commit()

    count = db_session.scalar(
        select(func.count()).select_from(Option).where(
            Option.question_id == question.id
        )
    )
    assert count == 4


def test_option_position_five_is_rejected(db_session):
    category = make_category(db_session)
    question = make_question(db_session, category)
    db_session.add(Option(question_id=question.id, text="Пятый", position=5))

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_duplicate_option_position_is_rejected(db_session):
    category = make_category(db_session)
    question = make_question(db_session, category)
    db_session.add(Option(question_id=question.id, text="Другой", position=1))

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_duplicate_option_text_ignoring_case_is_rejected(db_session):
    category = make_category(db_session)
    question = make_question(db_session, category, options=("Да",))
    db_session.add(Option(question_id=question.id, text="да", position=2))

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_two_published_questions_on_one_date_are_rejected(db_session):
    category = make_category(db_session)
    make_question(
        db_session,
        category,
        slug="q-one",
        status="published",
        publish_date=date(2030, 1, 1),
    )
    db_session.commit()

    with pytest.raises(IntegrityError):
        make_question(
            db_session,
            category,
            slug="q-two",
            status="published",
            publish_date=date(2030, 1, 1),
        )

def test_archived_question_frees_its_date(db_session):
    category = make_category(db_session)
    first = make_question(
        db_session,
        category,
        slug="q-archived",
        status="published",
        publish_date=date(2030, 1, 1),
    )
    db_session.commit()

    first.status = "archived"
    first.archived_at = datetime.now(timezone.utc)
    db_session.commit()

    second = make_question(
        db_session,
        category,
        slug="q-new",
        status="published",
        publish_date=date(2030, 1, 1),
    )
    db_session.commit()

    assert second.id is not None


def test_published_question_requires_date(db_session):
    category = make_category(db_session)

    with pytest.raises(IntegrityError):
        make_question(
            db_session,
            category,
            status="published",
            publish_date=None,
        )


def test_question_title_length_is_checked(db_session):
    category = make_category(db_session)

    with pytest.raises(IntegrityError):
        make_question(db_session, category, title="Коротко")


def test_question_with_votes_cannot_be_deleted(db_session):
    user = make_user(db_session)
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        status="published",
        publish_date=date(2030, 1, 1),
    )
    make_vote(db_session, user, question, question.options[0])
    db_session.commit()

    with pytest.raises(IntegrityError):
        db_session.execute(delete(Question).where(Question.id == question.id))
        db_session.commit()


def test_draft_question_deletion_cascades_options(db_session):
    category = make_category(db_session)
    question = make_question(db_session, category)
    question_id = question.id
    db_session.commit()

    db_session.execute(delete(Question).where(Question.id == question_id))
    db_session.commit()

    count = db_session.scalar(
        select(func.count()).select_from(Option).where(
            Option.question_id == question_id
        )
    )
    assert count == 0


def test_category_with_questions_cannot_be_deleted(db_session):
    category = make_category(db_session)
    make_question(db_session, category)
    db_session.commit()

    with pytest.raises(IntegrityError):
        db_session.execute(delete(Category).where(Category.id == category.id))
        db_session.commit()


def test_feedback_requires_a_vote(db_session):
    user = make_user(db_session)
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        status="published",
        publish_date=date(2030, 1, 1),
    )
    db_session.commit()

    db_session.add(
        Feedback(
            user_id=user.id,
            question_id=question.id,
            rating=5,
            is_clear=True,
        )
    )

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_feedback_after_vote_is_allowed_once(db_session):
    user = make_user(db_session)
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        status="published",
        publish_date=date(2030, 1, 1),
    )
    make_vote(db_session, user, question, question.options[0])
    db_session.commit()

    db_session.add(
        Feedback(
            user_id=user.id,
            question_id=question.id,
            rating=5,
            is_clear=True,
        )
    )
    db_session.commit()

    db_session.add(
        Feedback(
            user_id=user.id,
            question_id=question.id,
            rating=4,
            is_clear=False,
        )
    )

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_feedback_rating_range_is_checked(db_session):
    user = make_user(db_session)
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        status="published",
        publish_date=date(2030, 1, 1),
    )
    make_vote(db_session, user, question, question.options[0])
    db_session.commit()

    db_session.add(
        Feedback(
            user_id=user.id,
            question_id=question.id,
            rating=6,
            is_clear=True,
        )
    )

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_achievement_is_granted_once(db_session):
    user = make_user(db_session)
    achievement = Achievement(
        code="first_vote",
        name="Первый голос",
        description="Проголосуйте впервые.",
    )
    db_session.add(achievement)
    db_session.commit()

    db_session.add(
        UserAchievement(user_id=user.id, achievement_id=achievement.id)
    )
    db_session.commit()

    db_session.add(
        UserAchievement(user_id=user.id, achievement_id=achievement.id)
    )

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_duplicate_question_slug_is_rejected(db_session):
    category = make_category(db_session)
    make_question(db_session, category, slug="q-same")
    db_session.commit()

    with pytest.raises(IntegrityError):
        make_question(
            db_session,
            category,
            slug="q-same",
            title="Другой тестовый вопрос?",
        )


def test_duplicate_achievement_code_is_rejected(db_session):
    first = Achievement(code="streak_7", name="Одна", description="Описание")
    db_session.add(first)
    db_session.commit()

    db_session.add(Achievement(code="streak_7", name="Две", description="Описание"))

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_duplicate_refresh_token_hash_is_rejected(db_session):
    user = make_user(db_session)
    db_session.commit()
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)

    for _ in range(2):
        db_session.add(
            RefreshToken(
                user_id=user.id,
                family_id=uuid.uuid4(),
                token_hash="a" * 64,
                expires_at=expires_at,
            )
        )

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_email_must_be_lowercase_and_unique(db_session):
    with pytest.raises(IntegrityError):
        make_user(db_session, email="User@Example.com", username="first")

    db_session.rollback()

    make_user(db_session, email="user@example.com", username="first")
    db_session.commit()

    with pytest.raises(IntegrityError):
        make_user(db_session, email="user@example.com", username="second")


def test_username_is_unique_ignoring_case(db_session):
    make_user(db_session, email="one@example.com", username="Alex")
    db_session.commit()

    with pytest.raises(IntegrityError):
        make_user(db_session, email="two@example.com", username="alex")


def test_role_check_is_enforced(db_session):
    with pytest.raises(IntegrityError):
        make_user(db_session, role="moderator")


def test_question_status_check_is_enforced(db_session):
    category = make_category(db_session)

    with pytest.raises(IntegrityError):
        make_question(db_session, category, status="deleted")


def test_suggestion_question_id_is_unique(db_session):
    user = make_user(db_session)
    category = make_category(db_session)
    question = make_question(db_session, category)

    first = Suggestion(
        user_id=user.id,
        category_id=category.id,
        question_id=question.id,
        title="Первое предложение вопроса",
    )
    db_session.add(first)
    db_session.commit()

    db_session.add(
        Suggestion(
            user_id=user.id,
            category_id=category.id,
            question_id=question.id,
            title="Второе предложение вопроса",
        )
    )

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_deleting_linked_question_sets_suggestion_question_id_to_null(db_session):
    user = make_user(db_session)
    category = make_category(db_session)
    question = make_question(db_session, category)
    suggestion = Suggestion(
        user_id=user.id,
        category_id=category.id,
        question_id=question.id,
        title="Предложение с черновиком",
        status="approved",
    )
    db_session.add(suggestion)
    db_session.commit()

    question_id = question.id
    db_session.execute(delete(Question).where(Question.id == question_id))
    db_session.commit()
    db_session.refresh(suggestion)

    assert suggestion.question_id is None

from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.core.clock import get_today
from app.models import Category, Feedback, Question, Suggestion, User, Vote
from tests.api.admin_helpers import auth, create_admin, create_user, make_admin_user
from tests.factories import make_category, make_question, make_user, make_vote


TODAY = date(2030, 3, 10)


@pytest.fixture()
def fixed_today():
    from app.main import app

    app.dependency_overrides[get_today] = lambda: TODAY
    yield TODAY
    app.dependency_overrides.pop(get_today, None)


def test_analytics_totals_activity_and_popular_categories(
    client,
    db_session,
    fixed_today,
):
    category = make_category(db_session, name="Категория аналитики", slug="analytics")
    other = make_category(db_session, name="Другая", slug="other-analytics")

    published = make_question(
        db_session,
        category,
        slug="q-analytics-published",
        status="published",
        publish_date=TODAY,
    )
    archived = make_question(
        db_session,
        category,
        slug="q-analytics-archived",
        status="archived",
        publish_date=TODAY - timedelta(days=2),
    )
    draft = make_question(db_session, category, slug="q-analytics-draft")
    other_question = make_question(
        db_session,
        other,
        slug="q-analytics-other",
        status="published",
        publish_date=TODAY - timedelta(days=1),
    )

    first = make_user(db_session, email="a1@example.com", username="user1")
    second = make_user(db_session, email="a2@example.com", username="user2")
    vote = make_vote(db_session, first, published, published.options[0])
    vote.created_at = datetime(2030, 3, 10, 12, tzinfo=timezone.utc)
    vote = make_vote(db_session, second, published, published.options[1])
    vote.created_at = datetime(2030, 3, 10, 12, tzinfo=timezone.utc)
    vote = make_vote(db_session, first, archived, archived.options[0])
    vote.created_at = datetime(2030, 3, 8, 12, tzinfo=timezone.utc)
    vote = make_vote(db_session, second, other_question, other_question.options[0])
    vote.created_at = datetime(2030, 3, 10, 13, tzinfo=timezone.utc)

    db_session.add(
        Feedback(
            user_id=first.id,
            question_id=published.id,
            rating=5,
            is_clear=True,
        )
    )
    db_session.add(
        Suggestion(
            user_id=first.id,
            category_id=category.id,
            title="Аналитическое предложение",
            status="pending",
        )
    )
    db_session.commit()

    admin_token = create_admin(client, db_session, email="analytics-admin@example.com", username="analyticsadmin")

    response = client.get("/api/admin/analytics", headers=auth(admin_token))

    assert response.status_code == 200
    body = response.json()
    assert body["totals"]["users"] == 3
    assert body["totals"]["votes"] == 4
    assert body["totals"]["questions_by_status"] == {
        "draft": 1,
        "published": 2,
        "archived": 1,
    }
    assert body["totals"]["suggestions_by_status"]["pending"] == 1
    assert body["totals"]["feedback_count"] == 1
    assert body["totals"]["average_rating"] == 5.0

    assert len(body["activity_last_30_days"]) == 30
    assert body["activity_last_30_days"][-1]["date"] == str(TODAY)
    assert body["activity_last_30_days"][-1]["votes"] == 3
    assert body["activity_last_30_days"][-1]["voters"] == 2

    popular = {item["name"]: item["votes"] for item in body["popular_categories"]}
    assert popular["Категория аналитики"] == 3
    assert popular["Другая"] == 1


def test_analytics_empty_database_has_zero_days_and_null_rating(
    client,
    db_session,
    fixed_today,
):
    admin_token = create_admin(client, db_session, email="empty-admin@example.com", username="emptyadmin")

    response = client.get("/api/admin/analytics", headers=auth(admin_token))

    assert response.status_code == 200
    body = response.json()
    assert body["totals"]["votes"] == 0
    assert body["totals"]["average_rating"] is None
    assert body["totals"]["questions_by_status"] == {
        "draft": 0,
        "published": 0,
        "archived": 0,
    }
    assert len(body["activity_last_30_days"]) == 30
    assert all(day["voters"] == 0 and day["votes"] == 0 for day in body["activity_last_30_days"])
    assert body["popular_categories"] == []

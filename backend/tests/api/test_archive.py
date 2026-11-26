from datetime import date, timedelta

import pytest
from sqlalchemy import event, select

from app.api.routes import questions as questions_module
from app.core.clock import get_today
from app.db.session import SessionLocal, engine
from app.models import Vote
from tests.factories import make_category, make_question, make_user, make_vote


ORIGIN = "http://localhost:5173"
PASSWORD = "password123"
TODAY = date(2030, 3, 1)


@pytest.fixture()
def fixed_today():
    from app.main import app

    app.dependency_overrides[get_today] = lambda: TODAY
    yield TODAY
    app.dependency_overrides.pop(get_today, None)


def create_questions(db_session):
    category = make_category(db_session, name="Общая", slug="common")
    dates = {
        "yesterday": TODAY - timedelta(days=1),
        "two_days": TODAY - timedelta(days=2),
        "sixty": TODAY - timedelta(days=60),
        "sixty_one": TODAY - timedelta(days=61),
    }

    questions = {}

    for name, publish_date in dates.items():
        questions[name] = make_question(
            db_session,
            category,
            slug=f"q-{name}",
            status="published",
            publish_date=publish_date,
        )

    questions["today"] = make_question(
        db_session,
        category,
        slug="q-today",
        status="published",
        publish_date=TODAY,
    )
    questions["future"] = make_question(
        db_session,
        category,
        slug="q-future",
        status="published",
        publish_date=TODAY + timedelta(days=1),
    )
    questions["draft"] = make_question(
        db_session,
        category,
        slug="q-draft",
        status="draft",
    )
    questions["archived"] = make_question(
        db_session,
        category,
        slug="q-archived",
        status="archived",
        publish_date=TODAY - timedelta(days=3),
    )

    db_session.commit()
    return questions, category


def test_archive_default_window_and_filters(client, db_session, fixed_today):
    create_questions(db_session)

    response = client.get("/api/questions", params={"page_size": 50})

    assert response.status_code == 200
    body = response.json()
    dates = {item["publish_date"] for item in body["items"]}
    assert str(fixed_today - timedelta(days=1)) in dates
    assert str(fixed_today - timedelta(days=2)) in dates
    assert str(fixed_today - timedelta(days=60)) in dates
    assert str(fixed_today - timedelta(days=61)) not in dates
    assert str(fixed_today) not in dates
    assert body["total"] == 3
    assert body["page"] == 1
    assert body["page_size"] == 50
    assert body["total_pages"] == 1


def test_archive_pagination(client, db_session, fixed_today):
    create_questions(db_session)

    first = client.get(
        "/api/questions",
        params={"page": 1, "page_size": 2},
    )
    second = client.get(
        "/api/questions",
        params={"page": 2, "page_size": 2},
    )
    beyond = client.get(
        "/api/questions",
        params={"page": 99, "page_size": 2},
    )

    assert first.json()["total_pages"] == 2
    assert len(first.json()["items"]) == 2
    assert len(second.json()["items"]) == 1
    assert beyond.json()["items"] == []
    assert beyond.json()["total_pages"] == 2


def test_archive_category_filter_and_unknown_category(client, db_session, fixed_today):
    questions, category = create_questions(db_session)
    other = make_category(db_session, name="Другая", slug="other")
    make_question(
        db_session,
        other,
        slug="q-other",
        status="published",
        publish_date=TODAY - timedelta(days=4),
    )
    db_session.commit()

    filtered = client.get(
        "/api/questions",
        params={"category": category.slug},
    )
    unknown = client.get(
        "/api/questions",
        params={"category": "missing"},
    )

    assert filtered.status_code == 200
    assert filtered.json()["total"] == 3
    assert all(
        item["category"]["slug"] == category.slug
        for item in filtered.json()["items"]
    )

    assert unknown.status_code == 200
    assert unknown.json()["items"] == []
    assert unknown.json()["total"] == 0


def test_archive_date_filters_and_invalid_range(client, db_session, fixed_today):
    create_questions(db_session)

    one_day = client.get(
        "/api/questions",
        params={
            "date_from": str(TODAY - timedelta(days=1)),
            "date_to": str(TODAY - timedelta(days=1)),
        },
    )
    assert one_day.status_code == 200
    assert one_day.json()["total"] == 1
    assert one_day.json()["items"][0]["publish_date"] == str(
        TODAY - timedelta(days=1)
    )

    invalid = client.get(
        "/api/questions",
        params={
            "date_from": str(TODAY - timedelta(days=1)),
            "date_to": str(TODAY - timedelta(days=5)),
        },
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "invalid_date_range"

    clamped = client.get(
        "/api/questions",
        params={"date_to": str(TODAY + timedelta(days=5))},
    )
    assert clamped.status_code == 200
    assert all(
        item["publish_date"] < str(TODAY)
        for item in clamped.json()["items"]
    )


def test_archive_excludes_today_future_draft_and_archived(client, db_session, fixed_today):
    create_questions(db_session)

    response = client.get("/api/questions", params={"page_size": 50})
    slugs = {item["slug"] for item in response.json()["items"]}

    assert "q-today" not in slugs
    assert "q-future" not in slugs
    assert "q-draft" not in slugs
    assert "q-archived" not in slugs


def test_archive_results_match_question_results(client, db_session, fixed_today):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-results",
        status="published",
        publish_date=TODAY - timedelta(days=1),
        options=("Первый", "Второй"),
    )
    first_user = make_user(db_session, email="one@example.com", username="one")
    second_user = make_user(db_session, email="two@example.com", username="two")
    make_vote(db_session, first_user, question, question.options[0])
    make_vote(db_session, second_user, question, question.options[0])
    db_session.commit()

    archive = client.get(
        "/api/questions",
        params={"date_from": str(TODAY - timedelta(days=1))},
    )
    archive_item = next(
        item for item in archive.json()["items"] if item["id"] == question.id
    )
    results = client.get(f"/api/questions/{question.id}/results")

    assert archive_item["total_votes"] == results.json()["total_votes"] == 2
    assert archive_item["options"] == results.json()["options"]


def test_archive_returns_user_option_for_authenticated_user(client, db_session, fixed_today):
    from app.services.auth_service import register_user

    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-user-option",
        status="published",
        publish_date=TODAY - timedelta(days=1),
    )
    user = register_user(
        db_session,
        email="voter@example.com",
        username="voter",
        password=PASSWORD,
    )
    make_vote(db_session, user, question, question.options[0])
    db_session.commit()

    login = client.post(
        "/api/auth/login",
        json={"email": "voter@example.com", "password": PASSWORD},
        headers={"Origin": ORIGIN},
    )
    token = login.json()["access_token"]

    response = client.get(
        "/api/questions",
        params={"date_from": str(TODAY - timedelta(days=1))},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["user_option_id"] == question.options[0].id


def test_archive_query_count_does_not_depend_on_page_size(client, db_session, fixed_today):
    create_questions(db_session)
    statements = []

    def before_cursor_execute(*args):
        statements.append(args[2])

    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    try:
        client.get("/api/questions", params={"page_size": 1})
        small_count = len(statements)

        statements.clear()
        client.get("/api/questions", params={"page_size": 10})
        large_count = len(statements)
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor_execute)

    assert small_count == large_count


def test_categories_are_sorted_by_name(client, db_session):
    make_category(db_session, name="Ягоды", slug="berries")
    make_category(db_session, name="Арбузы", slug="watermelons")
    db_session.commit()

    response = client.get("/api/categories")

    assert response.status_code == 200
    names = [category["name"] for category in response.json()]
    assert names == sorted(names)

import re
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.core.clock import get_today
from app.db.session import SessionLocal
from app.models import Option, Question, User
from tests.api.admin_helpers import auth, create_admin, create_user, make_admin_user
from tests.factories import make_category, make_question, make_user, make_vote


TODAY = date(2030, 3, 1)


@pytest.fixture()
def fixed_today():
    from app.main import app

    app.dependency_overrides[get_today] = lambda: TODAY
    yield TODAY
    app.dependency_overrides.pop(get_today, None)


def create_payload(category, **overrides):
    payload = {
        "title": "Админский тестовый вопрос?",
        "category_id": category.id,
        "options": ["Первый", "Второй"],
    }
    payload.update(overrides)
    return payload


def test_admin_endpoints_require_admin(client, db_session, fixed_today):
    category = make_category(db_session)
    question = make_question(db_session, category, slug="q-guard")
    suggestion = None
    db_session.commit()
    user_token = create_user(client)

    endpoints = [
        ("get", "/api/admin/questions", None),
        ("get", f"/api/admin/questions/{question.id}", None),
        ("post", "/api/admin/questions", create_payload(category)),
        ("put", f"/api/admin/questions/{question.id}", create_payload(category)),
        ("delete", f"/api/admin/questions/{question.id}", None),
        ("post", f"/api/admin/questions/{question.id}/publish", {}),
        ("post", f"/api/admin/questions/{question.id}/archive", {}),
        ("get", f"/api/admin/questions/{question.id}/feedback", None),
        ("get", "/api/admin/categories", None),
        ("post", "/api/admin/categories", {"name": "Новая", "slug": "new-cat"}),
        ("put", f"/api/admin/categories/{category.id}", {"name": "X", "slug": "x-cat"}),
        ("delete", f"/api/admin/categories/{category.id}", None),
        ("get", "/api/admin/suggestions", None),
        ("post", "/api/admin/suggestions/999/approve", {}),
        ("post", "/api/admin/suggestions/999/reject", {"note": "Нет"}),
        ("get", "/api/admin/users", None),
        ("patch", "/api/admin/users/999/role", {"role": "admin"}),
        ("get", "/api/admin/analytics", None),
    ]

    for method, path, body in endpoints:
        kwargs = {"json": body} if body is not None else {}
        unauthorized = getattr(client, method)(path, **kwargs)
        assert unauthorized.status_code == 401, (method, path)

        forbidden = getattr(client, method)(
            path,
            headers=auth(user_token),
            **kwargs,
        )
        assert forbidden.status_code == 403, (method, path)
        assert forbidden.json()["error"]["code"] == "admin_required"


def test_create_question_with_custom_slug(client, db_session):
    category = make_category(db_session)
    db_session.commit()
    token = create_admin(client, db_session)

    response = client.post(
        "/api/admin/questions",
        json=create_payload(category, slug="custom-question-slug"),
        headers=auth(token),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["slug"] == "custom-question-slug"
    assert body["status"] == "draft"
    assert body["publish_date"] is None
    assert body["votes_count"] == 0
    assert body["suggestion_id"] is None
    assert body["results"]["total_votes"] == 0
    assert len(body["options"]) == 2


def test_create_question_generates_slug(client, db_session):
    category = make_category(db_session)
    db_session.commit()
    token = create_admin(client, db_session)

    response = client.post(
        "/api/admin/questions",
        json=create_payload(category),
        headers=auth(token),
    )

    assert response.status_code == 201
    assert re.fullmatch(r"q-[a-f0-9]{8}", response.json()["slug"])


def test_create_question_rejects_reserved_and_duplicate_slug(client, db_session):
    category = make_category(db_session)
    db_session.commit()
    token = create_admin(client, db_session)

    reserved = client.post(
        "/api/admin/questions",
        json=create_payload(category, slug="today"),
        headers=auth(token),
    )
    assert reserved.status_code == 422
    assert reserved.json()["error"]["code"] == "reserved_slug"

    first = client.post(
        "/api/admin/questions",
        json=create_payload(category, slug="same-slug"),
        headers=auth(token),
    )
    assert first.status_code == 201

    duplicate = client.post(
        "/api/admin/questions",
        json=create_payload(category, slug="same-slug"),
        headers=auth(token),
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "slug_taken"


@pytest.mark.parametrize("options", [["Один"], ["1", "2", "3", "4", "5"], ["Да", "да"]])
def test_create_question_validates_options(client, db_session, options):
    category = make_category(db_session)
    db_session.commit()
    token = create_admin(client, db_session)

    response = client.post(
        "/api/admin/questions",
        json=create_payload(category, options=options),
        headers=auth(token),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_create_question_rejects_unknown_category(client, db_session):
    token = create_admin(client, db_session)

    response = client.post(
        "/api/admin/questions",
        json={
            "title": "Вопрос с чужой категорией?",
            "category_id": 999999,
            "options": ["Да", "Нет"],
        },
        headers=auth(token),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "category_not_found"


def test_update_draft_question(client, db_session):
    category = make_category(db_session)
    question = make_question(db_session, category, slug="q-update")
    db_session.commit()
    token = create_admin(client, db_session)

    response = client.put(
        f"/api/admin/questions/{question.id}",
        json=create_payload(
            category,
            title="Обновлённый вопрос админа?",
            options=["Новый первый", "Новый второй", "Новый третий"],
            slug="q-updated",
            publish_date=str(TODAY),
        ),
        headers=auth(token),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Обновлённый вопрос админа?"
    assert body["slug"] == "q-updated"
    assert body["publish_date"] == str(TODAY)
    assert len(body["options"]) == 3


def test_update_question_locked_after_vote(client, db_session):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-voted",
        status="published",
        publish_date=TODAY,
    )
    user = make_user(db_session, email="lock@example.com", username="lockuser")
    make_vote(db_session, user, question, question.options[0])
    db_session.commit()
    token = create_admin(client, db_session)

    response = client.put(
        f"/api/admin/questions/{question.id}",
        json=create_payload(category, publish_date=str(TODAY)),
        headers=auth(token),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "question_locked"


def test_update_archived_question_is_locked(client, db_session):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-arch-lock",
        status="archived",
        publish_date=TODAY,
    )
    db_session.commit()
    token = create_admin(client, db_session)

    response = client.put(
        f"/api/admin/questions/{question.id}",
        json=create_payload(category, publish_date=str(TODAY)),
        headers=auth(token),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "question_locked"


def test_slug_change_after_publication_is_rejected(client, db_session):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-published-slug",
        status="published",
        publish_date=TODAY,
    )
    db_session.commit()
    token = create_admin(client, db_session)

    response = client.put(
        f"/api/admin/questions/{question.id}",
        json=create_payload(category, slug="q-new-slug", publish_date=str(TODAY)),
        headers=auth(token),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "question_locked"


def test_delete_draft_question_cascades_options(client, db_session):
    category = make_category(db_session)
    question = make_question(db_session, category, slug="q-delete")
    db_session.commit()
    token = create_admin(client, db_session)

    response = client.delete(
        f"/api/admin/questions/{question.id}",
        headers=auth(token),
    )

    assert response.status_code == 204
    with SessionLocal() as session:
        assert session.get(Question, question.id) is None
        assert session.scalar(
            select(Option.id).where(Option.question_id == question.id)
        ) is None


def test_published_question_cannot_be_deleted(client, db_session):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-no-delete",
        status="published",
        publish_date=TODAY,
    )
    db_session.commit()
    token = create_admin(client, db_session)

    response = client.delete(
        f"/api/admin/questions/{question.id}",
        headers=auth(token),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "question_not_deletable"


def test_publish_question_and_date_taken(client, db_session):
    category = make_category(db_session)
    db_session.commit()
    token = create_admin(client, db_session)

    first = client.post(
        "/api/admin/questions",
        json=create_payload(category, publish_date=str(TODAY)),
        headers=auth(token),
    ).json()
    published = client.post(
        f"/api/admin/questions/{first['id']}/publish",
        json={},
        headers=auth(token),
    )
    assert published.status_code == 200
    assert published.json()["status"] == "published"
    assert published.json()["published_at"] is not None

    second = client.post(
        "/api/admin/questions",
        json=create_payload(category, publish_date=str(TODAY)),
        headers=auth(token),
    ).json()
    conflict = client.post(
        f"/api/admin/questions/{second['id']}/publish",
        json={},
        headers=auth(token),
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "date_taken"


def test_publish_requires_future_or_today_date(client, db_session, fixed_today):
    category = make_category(db_session)
    db_session.commit()
    token = create_admin(client, db_session)

    no_date = client.post(
        "/api/admin/questions",
        json=create_payload(category),
        headers=auth(token),
    ).json()
    missing = client.post(
        f"/api/admin/questions/{no_date['id']}/publish",
        json={},
        headers=auth(token),
    )
    assert missing.status_code == 422
    assert missing.json()["error"]["code"] == "invalid_publish_date"

    past = client.post(
        "/api/admin/questions",
        json=create_payload(
            category,
            title="Вопрос с прошлой датой?",
            publish_date=str(TODAY - timedelta(days=1)),
        ),
        headers=auth(token),
    ).json()
    print("DEBUG_PAST", past)
    print("DEBUG_TODAY", TODAY)
    past_response = client.post(
        f"/api/admin/questions/{past['id']}/publish",
        json={},
        headers=auth(token),
    )
    print("DEBUG_PUBLISH", past_response.json())
    assert past_response.status_code == 422
    assert past_response.json()["error"]["code"] == "invalid_publish_date"


def test_publish_requires_two_options(client, db_session, fixed_today):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-one-option",
        status="draft",
        publish_date=TODAY,
        options=("Один", "Два"),
    )
    question.options.pop()
    db_session.commit()
    token = create_admin(client, db_session)

    response = client.post(
        f"/api/admin/questions/{question.id}/publish",
        json={},
        headers=auth(token),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_options_count"


def test_archive_frees_date_but_keeps_slug(client, db_session):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-archive-date",
        status="published",
        publish_date=TODAY,
    )
    db_session.commit()
    token = create_admin(client, db_session)

    archived = client.post(
        f"/api/admin/questions/{question.id}/archive",
        headers=auth(token),
    )
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"

    replacement = client.post(
        "/api/admin/questions",
        json=create_payload(
            category,
            title="Замена архивного вопроса?",
            slug="q-archive-replacement",
            publish_date=str(TODAY),
        ),
        headers=auth(token),
    ).json()
    published = client.post(
        f"/api/admin/questions/{replacement['id']}/publish",
        json={},
        headers=auth(token),
    )
    assert published.status_code == 200

    duplicate_slug = client.post(
        "/api/admin/questions",
        json=create_payload(category, slug="q-archive-date"),
        headers=auth(token),
    )
    assert duplicate_slug.status_code == 409


def test_admin_question_list_filters_and_votes_count(client, db_session, fixed_today):
    category = make_category(db_session)
    draft = make_question(db_session, category, slug="q-draft-list")
    published = make_question(
        db_session,
        category,
        slug="q-pub-list",
        status="published",
        publish_date=TODAY,
    )
    user = make_user(db_session, email="count@example.com", username="countuser")
    make_vote(db_session, user, published, published.options[0])
    db_session.commit()
    token = create_admin(client, db_session)

    response = client.get(
        "/api/admin/questions",
        params={"status": "published"},
        headers=auth(token),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == published.id
    assert body["items"][0]["votes_count"] == 1
    assert "results" not in body["items"][0]


def test_admin_question_feedback_summary(client, db_session, fixed_today):
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        slug="q-feedback-admin",
        status="published",
        publish_date=TODAY,
    )
    db_session.commit()
    user_token = create_user(client, email="fb-admin@example.com", username="fbadmin")
    vote = client.post(
        f"/api/questions/{question.id}/vote",
        json={"option_id": question.options[0].id},
        headers=auth(user_token),
    )
    assert vote.status_code == 201
    feedback = client.post(
        f"/api/questions/{question.id}/feedback",
        json={"rating": 5, "is_clear": True, "comment": "Отлично"},
        headers=auth(user_token),
    )
    assert feedback.status_code == 201
    admin_token = create_admin(client, db_session)

    response = client.get(
        f"/api/admin/questions/{question.id}/feedback",
        headers=auth(admin_token),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["count"] == 1
    assert body["summary"]["average_rating"] == 5.0
    assert body["summary"]["positive_share"] == 1.0
    assert body["summary"]["unclear_share"] == 0.0
    assert body["items"][0]["username"] == "fbadmin"
    assert body["items"][0]["comment"] == "Отлично"

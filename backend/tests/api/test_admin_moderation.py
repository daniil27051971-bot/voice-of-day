from datetime import date

import pytest

from app.core.clock import get_today
from app.db.session import SessionLocal
from app.models import Question, Suggestion
from tests.api.admin_helpers import auth, create_admin, create_user
from tests.factories import make_category


PASSWORD = "password123"
TODAY = date(2030, 3, 1)


@pytest.fixture()
def fixed_today():
    from app.main import app

    app.dependency_overrides[get_today] = lambda: TODAY
    yield TODAY
    app.dependency_overrides.pop(get_today, None)


def create_suggestion(client, token, category):
    response = client.post(
        "/api/suggestions",
        json={
            "title": "Предложение на модерацию?",
            "category_id": category.id,
            "options": ["Первый", "Второй"],
        },
        headers=auth(token),
    )
    assert response.status_code == 201
    return response.json()


def test_moderation_approve_publish_and_delete_resets(client, db_session, fixed_today):
    category = make_category(db_session)
    db_session.commit()
    user_token = create_user(client, email="author-mod@example.com", username="authormod")
    suggestion = create_suggestion(client, user_token, category)
    admin_token = create_admin(client, db_session)

    listing = client.get(
        "/api/admin/suggestions",
        params={"status": "pending"},
        headers=auth(admin_token),
    )
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["user"]["username"] == "authormod"

    approved = client.post(
        f"/api/admin/suggestions/{suggestion['id']}/approve",
        json={"note": "Берём"},
        headers=auth(admin_token),
    )
    assert approved.status_code == 200
    approved_body = approved.json()
    assert approved_body["status"] == "approved"
    assert approved_body["question_id"] is not None

    question = db_session.get(Question, approved_body["question_id"])
    assert question.status == "draft"
    assert question.title == suggestion["title"]
    assert [option.text for option in question.options] == ["Первый", "Второй"]

    mine = client.get("/api/suggestions/me", headers=auth(user_token))
    assert mine.json()["items"][0]["status"] == "approved"
    assert mine.json()["items"][0]["question_slug"] is None

    published = client.post(
        f"/api/admin/questions/{question.id}/publish",
        json={"publish_date": str(TODAY)},
        headers=auth(admin_token),
    )
    assert published.status_code == 200

    mine = client.get("/api/suggestions/me", headers=auth(user_token))
    assert mine.json()["items"][0]["status"] == "published"
    assert mine.json()["items"][0]["question_slug"] == published.json()["slug"]

    # A new suggestion linked to a draft must go back to pending on deletion.
    second_user_token = create_user(
        client,
        email="author2-mod@example.com",
        username="authormod2",
    )
    second = create_suggestion(client, second_user_token, category)
    second_approved = client.post(
        f"/api/admin/suggestions/{second['id']}/approve",
        headers=auth(admin_token),
    ).json()
    deleted = client.delete(
        f"/api/admin/questions/{second_approved['question_id']}",
        headers=auth(admin_token),
    )
    assert deleted.status_code == 204

    with SessionLocal() as session:
        suggestion_row = session.get(Suggestion, second["id"])
        assert suggestion_row.status == "pending"
        assert suggestion_row.question_id is None


def test_moderation_reject_requires_note_and_repeats_are_rejected(
    client,
    db_session,
    fixed_today,
):
    category = make_category(db_session)
    db_session.commit()
    user_token = create_user(client, email="reject@example.com", username="rejectuser")
    suggestion = create_suggestion(client, user_token, category)
    admin_token = create_admin(client, db_session)

    without_note = client.post(
        f"/api/admin/suggestions/{suggestion['id']}/reject",
        json={},
        headers=auth(admin_token),
    )
    assert without_note.status_code == 422

    rejected = client.post(
        f"/api/admin/suggestions/{suggestion['id']}/reject",
        json={"note": "Не подходит по теме"},
        headers=auth(admin_token),
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    assert rejected.json()["moderation_note"] == "Не подходит по теме"

    repeated = client.post(
        f"/api/admin/suggestions/{suggestion['id']}/reject",
        json={"note": "Ещё раз"},
        headers=auth(admin_token),
    )
    assert repeated.status_code == 409
    assert repeated.json()["error"]["code"] == "invalid_status"

from sqlalchemy import select

from app.models import User
from tests.api.admin_helpers import auth, create_admin, create_user, make_admin_user


def test_admin_users_list_filters_and_votes(client, db_session):
    admin_token = create_admin(client, db_session, email="admin-users@example.com", username="adminusers")
    create_user(client, email="alice@example.com", username="alice")
    create_user(client, email="bob@example.com", username="bob")
    db_session.commit()

    listing = client.get("/api/admin/users", headers=auth(admin_token))
    assert listing.status_code == 200
    assert listing.json()["total"] == 3

    search = client.get(
        "/api/admin/users",
        params={"q": "alice"},
        headers=auth(admin_token),
    )
    assert search.json()["total"] == 1
    assert search.json()["items"][0]["email"] == "alice@example.com"

    admins = client.get(
        "/api/admin/users",
        params={"role": "admin"},
        headers=auth(admin_token),
    )
    assert admins.json()["total"] == 1


def test_admin_can_change_role_but_not_own(client, db_session):
    admin_token = create_admin(client, db_session, email="admin-role@example.com", username="adminrole")
    create_user(client, email="target@example.com", username="target")
    target = db_session.scalar(select(User).where(User.email == "target@example.com"))

    changed = client.patch(
        f"/api/admin/users/{target.id}/role",
        json={"role": "admin"},
        headers=auth(admin_token),
    )
    assert changed.status_code == 200
    assert changed.json()["role"] == "admin"

    self_change = client.patch(
        "/api/admin/users/1/role",
        json={"role": "user"},
        headers=auth(admin_token),
    )
    # The first registered user in this test is the admin.
    assert self_change.status_code == 409
    assert self_change.json()["error"]["code"] == "cannot_change_own_role"


def test_admin_role_validation_and_missing_user(client, db_session):
    admin_token = create_admin(client, db_session, email="admin-invalid@example.com", username="admininvalid")

    invalid = client.patch(
        "/api/admin/users/999/role",
        json={"role": "moderator"},
        headers=auth(admin_token),
    )
    missing = client.patch(
        "/api/admin/users/999/role",
        json={"role": "admin"},
        headers=auth(admin_token),
    )

    assert invalid.status_code == 422
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "user_not_found"


def test_admin_user_votes_count(client, db_session):
    from datetime import date

    from tests.factories import make_category, make_question, make_vote

    admin_token = create_admin(client, db_session, email="admin-votes@example.com", username="adminvotes")
    create_user(client, email="voter-admin@example.com", username="voteradmin")
    voter = db_session.scalar(select(User).where(User.email == "voter-admin@example.com"))
    category = make_category(db_session)
    question = make_question(
        db_session,
        category,
        status="published",
        publish_date=date.today(),
    )
    make_vote(db_session, voter, question, question.options[0])
    db_session.commit()

    response = client.get(
        "/api/admin/users",
        params={"q": "voteradmin"},
        headers=auth(admin_token),
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["votes_count"] == 1

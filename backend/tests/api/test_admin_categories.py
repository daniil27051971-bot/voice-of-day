import pytest

from app.models import Category
from tests.api.admin_helpers import auth, create_admin
from tests.factories import make_category, make_question, make_user


def test_admin_categories_crud(client, db_session):
    token = create_admin(client, db_session)
    category = make_category(db_session, name="Старая", slug="old-category")
    make_question(db_session, category)
    db_session.commit()

    listing = client.get("/api/admin/categories", headers=auth(token))
    assert listing.status_code == 200
    assert listing.json()[0]["questions_count"] == 1

    created = client.post(
        "/api/admin/categories",
        json={"name": "Новая категория", "slug": "new-category"},
        headers=auth(token),
    )
    assert created.status_code == 201
    assert created.json()["questions_count"] == 0
    category_id = created.json()["id"]

    updated = client.put(
        f"/api/admin/categories/{category_id}",
        json={"name": "Обновлённая", "slug": "updated-category"},
        headers=auth(token),
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Обновлённая"

    deleted = client.delete(
        f"/api/admin/categories/{category_id}",
        headers=auth(token),
    )
    assert deleted.status_code == 204
    db_session.expire_all()
    assert db_session.get(Category, category_id) is None


def test_admin_categories_duplicates(client, db_session):
    token = create_admin(client, db_session)
    make_category(db_session, name="Первая", slug="first")
    db_session.commit()

    name_duplicate = client.post(
        "/api/admin/categories",
        json={"name": "Первая", "slug": "another"},
        headers=auth(token),
    )
    slug_duplicate = client.post(
        "/api/admin/categories",
        json={"name": "Другая", "slug": "first"},
        headers=auth(token),
    )

    assert name_duplicate.status_code == 409
    assert name_duplicate.json()["error"]["code"] == "category_name_taken"
    assert slug_duplicate.status_code == 409
    assert slug_duplicate.json()["error"]["code"] == "category_slug_taken"


def test_admin_category_in_use_cannot_be_deleted(client, db_session):
    token = create_admin(client, db_session)
    category = make_category(db_session)
    make_question(db_session, category)
    db_session.commit()

    response = client.delete(
        f"/api/admin/categories/{category.id}",
        headers=auth(token),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "category_in_use"


def test_admin_category_with_suggestion_cannot_be_deleted(client, db_session):
    token = create_admin(client, db_session)
    category = make_category(db_session)
    user = make_user(db_session, email="sugg-cat@example.com", username="suggcat")
    from app.models import Suggestion

    db_session.add(
        Suggestion(
            user_id=user.id,
            category_id=category.id,
            title="Предложение для категории",
        )
    )
    db_session.commit()

    response = client.delete(
        f"/api/admin/categories/{category.id}",
        headers=auth(token),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "category_in_use"

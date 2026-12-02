"""Asynchronous API integration tests."""

import asyncio

import pytest


ORIGIN = "http://localhost:5173"
PASSWORD = "password123"


async def register_and_login(
    client, *, email="async@example.com", username="async_user"
):
    registered = await client.post(
        "/api/auth/register",
        json={"email": email, "username": username, "password": PASSWORD},
    )
    assert registered.status_code == 201

    logged_in = await client.post(
        "/api/auth/login",
        json={"email": email, "password": PASSWORD},
        headers={"Origin": ORIGIN},
    )
    assert logged_in.status_code == 200
    return logged_in.json()["access_token"]


@pytest.mark.asyncio
async def test_async_health_endpoints_can_be_requested_concurrently(async_client):
    health, readiness = await asyncio.gather(
        async_client.get("/api/health"),
        async_client.get("/api/health/ready"),
    )

    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert readiness.status_code == 200
    assert readiness.json() == {"status": "ok", "database": "ok"}


@pytest.mark.asyncio
async def test_async_categories_endpoint_returns_sorted_categories(
    async_client, db_session
):
    from tests.factories import make_category

    make_category(db_session, name="Техника", slug="tech")
    make_category(db_session, name="Авто", slug="auto")
    db_session.commit()

    response = await async_client.get("/api/categories")

    assert response.status_code == 200
    assert [item["name"] for item in response.json()] == ["Авто", "Техника"]


@pytest.mark.asyncio
async def test_async_register_login_and_current_user_flow(async_client):
    token = await register_and_login(async_client)

    response = await async_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "async@example.com"
    assert response.json()["username"] == "async_user"


@pytest.mark.asyncio
async def test_async_protected_endpoint_rejects_anonymous_user(async_client):
    response = await async_client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"

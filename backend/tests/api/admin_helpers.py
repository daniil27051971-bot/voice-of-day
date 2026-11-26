from sqlalchemy import select

from app.core.security import hash_password
from app.models import User


ORIGIN = "http://localhost:5173"
PASSWORD = "password123"


def register(client, email, username, password=PASSWORD):
    return client.post(
        "/api/auth/register",
        json={"email": email, "username": username, "password": password},
    )


def login(client, email, password=PASSWORD):
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
        headers={"Origin": ORIGIN},
    )


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def create_admin(client, db_session, email="admin@example.com", username="admin"):
    assert register(client, email, username).status_code == 201
    user = db_session.scalar(select(User).where(User.email == email))
    user.role = "admin"
    db_session.commit()
    response = login(client, email)
    assert response.status_code == 200
    return response.json()["access_token"]


def create_user(client, email="user@example.com", username="user"):
    assert register(client, email, username).status_code == 201
    response = login(client, email)
    assert response.status_code == 200
    return response.json()["access_token"]


def make_admin_user(db_session, email="direct-admin@example.com", username="directadmin"):
    user = User(
        email=email,
        username=username,
        password_hash=hash_password(PASSWORD),
        role="admin",
    )
    db_session.add(user)
    db_session.commit()
    return user

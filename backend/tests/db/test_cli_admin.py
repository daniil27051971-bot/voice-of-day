from datetime import datetime, timezone

from sqlalchemy import func, select

from app import cli
from app.core.security import verify_password
from app.db.session import SessionLocal
from app.models import User
from tests.factories import make_user


PASSWORD = "admin-password-123"


def test_create_admin_creates_user_with_hashed_password(db_session, capsys):
    exit_code = cli.create_admin(
        email="Admin@Example.com",
        username="admin",
        password=PASSWORD,
    )

    assert exit_code == 0
    captured = capsys.readouterr()
    assert PASSWORD not in captured.out
    assert PASSWORD not in captured.err

    user = db_session.scalar(select(User).where(User.email == "admin@example.com"))
    assert user is not None
    assert user.role == "admin"
    assert user.password_hash != PASSWORD
    assert verify_password(PASSWORD, user.password_hash)


def test_create_admin_does_not_overwrite_existing_user_without_force(db_session, capsys):
    make_user(db_session, email="admin@example.com", username="admin", role="user")
    db_session.commit()

    exit_code = cli.create_admin(
        email="admin@example.com",
        username="admin",
        password=PASSWORD,
    )

    assert exit_code == 1
    user = db_session.scalar(select(User).where(User.email == "admin@example.com"))
    assert user.role == "user"
    assert "уже существует" in capsys.readouterr().err


def test_create_admin_force_updates_existing_user(db_session):
    make_user(db_session, email="admin@example.com", username="admin", role="user")
    db_session.commit()

    exit_code = cli.create_admin(
        email="admin@example.com",
        username="admin",
        password=PASSWORD,
        force=True,
    )

    assert exit_code == 0
    user = db_session.scalar(select(User).where(User.email == "admin@example.com"))
    assert user.role == "admin"
    assert verify_password(PASSWORD, user.password_hash)


def test_cli_create_admin_prompts_for_password_without_leaking_it(
    db_session,
    monkeypatch,
    capsys,
):
    monkeypatch.setattr(
        cli.getpass,
        "getpass",
        lambda prompt="": PASSWORD,
    )

    exit_code = cli.main(
        [
            "create-admin",
            "--email",
            "admin@example.com",
            "--username",
            "admin",
        ]
    )

    assert exit_code == 0
    captured = capsys.readouterr()
    assert PASSWORD not in captured.out
    assert PASSWORD not in captured.err
    assert db_session.scalar(select(func.count()).select_from(User)) == 1


def test_cli_create_admin_rejects_password_mismatch(monkeypatch, db_session):
    answers = iter([PASSWORD, "different-password"])
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt="": next(answers))

    exit_code = cli.main(
        [
            "create-admin",
            "--email",
            "admin@example.com",
            "--username",
            "admin",
        ]
    )

    assert exit_code == 1
    assert db_session.scalar(select(func.count()).select_from(User)) == 0

from sqlalchemy import func, select

from app import cli
from app.core.config import settings
from app.models import Achievement, Question


def test_cli_seed_refuses_production_and_creates_nothing(db_session, monkeypatch, capsys):
    monkeypatch.setattr(settings, "app_env", "production")

    exit_code = cli.main(["seed"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "production" in captured.err
    assert db_session.scalar(select(func.count()).select_from(Question)) == 0
    assert db_session.scalar(select(func.count()).select_from(Achievement)) == 0


def test_cli_seed_reference_is_allowed_in_production(db_session, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")

    exit_code = cli.main(["seed-reference"])

    assert exit_code == 0
    assert db_session.scalar(select(func.count()).select_from(Achievement)) == 6
    assert db_session.scalar(select(func.count()).select_from(Question)) == 0

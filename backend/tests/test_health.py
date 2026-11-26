from sqlalchemy.exc import SQLAlchemyError


def test_health_returns_ok(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_ready_returns_ok_when_database_is_available(client):
    response = client.get("/api/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_ready_returns_503_when_database_is_unavailable(client, monkeypatch):
    from app.api.routes import health as health_module

    class BrokenEngine:
        def connect(self):
            raise SQLAlchemyError("database is down")

    monkeypatch.setattr(health_module, "engine", BrokenEngine())

    response = client.get("/api/health/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "unavailable"}


def test_health_does_not_touch_database(client, monkeypatch):
    from app.api.routes import health as health_module

    class BrokenEngine:
        def connect(self):
            raise AssertionError("health must not query the database")

    monkeypatch.setattr(health_module, "engine", BrokenEngine())

    assert client.get("/api/health").status_code == 200

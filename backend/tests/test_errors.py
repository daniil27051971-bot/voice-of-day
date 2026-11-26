from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import AppError, register_exception_handlers


class Payload(BaseModel):
    name: str

    model_config = {"extra": "forbid"}


def build_test_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/boom")
    def boom():
        raise AppError("teapot", "Ошибка приложения", 418, {"answer": 42})

    @app.post("/validate")
    def validate(payload: Payload):
        return payload

    return app


def test_unknown_route_uses_error_envelope(client):
    response = client.get("/api/unknown-route")

    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "not_found"
    assert body["error"]["details"] is None


def test_method_not_allowed_uses_error_envelope(client):
    response = client.post("/api/health")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"


def test_app_error_handler_keeps_code_and_details():
    with TestClient(build_test_app()) as client:
        response = client.get("/boom")

    assert response.status_code == 418
    assert response.json() == {
        "error": {
            "code": "teapot",
            "message": "Ошибка приложения",
            "details": {"answer": 42},
        }
    }


def test_validation_error_uses_api_format():
    with TestClient(build_test_app()) as client:
        response = client.post("/validate", json={"unknown": "field"})

    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == "validation_error"
    assert body["message"] == "Некорректные данные"
    assert body["details"][0]["field"] == "name"

from datetime import date

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core.clock import get_today, now_utc, today_utc


def test_today_utc_is_current_utc_date():
    assert today_utc() == now_utc().date()


def test_get_today_dependency_can_be_overridden():
    app = FastAPI()

    @app.get("/today")
    def read_today(today: date = Depends(get_today)):
        return {"today": today.isoformat()}

    app.dependency_overrides[get_today] = lambda: date(2030, 1, 1)

    with TestClient(app) as client:
        response = client.get("/today")

    assert response.status_code == 200
    assert response.json() == {"today": "2030-01-01"}

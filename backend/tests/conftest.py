import pytest_asyncio
import httpx
import os
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from psycopg import sql
from sqlalchemy.engine import make_url


BACKEND_DIR = Path(__file__).resolve().parents[1]

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/voice_test",
)

# The application engine is created at import time, so point it at the test
# database before any app module is imported.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("APP_ENV", "test")
os.environ["RATE_LIMIT_ENABLED"] = "false"


def _ensure_test_database() -> None:
    url = make_url(TEST_DATABASE_URL)
    connection = psycopg.connect(
        host=url.host,
        port=url.port or 5432,
        user=url.username,
        password=url.password,
        dbname="postgres",
        connect_timeout=5,
        autocommit=True,
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s",
                (url.database,),
            )
            if cursor.fetchone() is None:
                cursor.execute(
                    sql.SQL("CREATE DATABASE {}").format(
                        sql.Identifier(url.database),
                    )
                )
    finally:
        connection.close()


@pytest.fixture(scope="session", autouse=True)
def prepared_database() -> None:
    _ensure_test_database()

    alembic_config = Config(str(BACKEND_DIR / "alembic.ini"))
    command.upgrade(alembic_config, "head")


@pytest.fixture(autouse=True)
def clean_database(prepared_database) -> None:
    from sqlalchemy import text as sql_text

    import app.models  # noqa: F401  # register every table
    from app.db.base import Base
    from app.db.session import engine

    table_names = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)

    with engine.begin() as connection:
        connection.execute(sql_text(f"TRUNCATE {table_names} RESTART IDENTITY CASCADE"))

    yield


@pytest.fixture()
def db_session():
    from app.db.session import SessionLocal

    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture()
def client() -> TestClient:
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client

@pytest_asyncio.fixture()
async def async_client():
    from app.main import app

    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as test_client:
        yield test_client

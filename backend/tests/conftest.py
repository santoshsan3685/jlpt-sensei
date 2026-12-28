"""Tests run on a real Postgres + pgvector (docker compose up -d db), in a throwaway database.

DATABASE_URL is deliberately ignored here, so a test run can never touch a real database.
"""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from alembic import command
from app.db.session import get_session
from app.main import app

BACKEND = Path(__file__).resolve().parents[1]
ADMIN_URL = os.environ.get(
    "TEST_DATABASE_ADMIN_URL", "postgresql+psycopg://postgres:postgres@localhost:54329/postgres"
)
TEST_DB = "jlpt_test"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    admin = create_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)"))
        conn.execute(text(f"CREATE DATABASE {TEST_DB}"))
    url = admin.url.set(database=TEST_DB)
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.exec_driver_sql((BACKEND / "db/local_supabase_shim.sql").read_text())
    config = Config(BACKEND / "alembic.ini")
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    yield engine
    engine.dispose()
    admin.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """A session whose work, commits included, is rolled back after the test."""
    with engine.connect() as conn:
        outer = conn.begin()
        with Session(bind=conn, join_transaction_mode="create_savepoint") as session:
            yield session
        outer.rollback()


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()

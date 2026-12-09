"""Integration tests run against a real PostgreSQL test database (ARCHITECTURE.md section 16)."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.db import get_session
from app.main import app

ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """A separate <name>_test database, migrated down and up so migrations are tested too."""
    url = make_url(get_settings().database_url)
    test_url = url.set(database=f"{url.database}_test")

    server = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with server.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": test_url.database}
        )
        if not exists:
            # The name comes from our own settings, not user input.
            connection.execute(text(f'CREATE DATABASE "{test_url.database}"'))
    server.dispose()

    config = Config(ALEMBIC_INI)
    config.attributes["database_url"] = test_url.render_as_string(hide_password=False)
    command.downgrade(config, "base")
    command.upgrade(config, "head")

    test_engine = create_engine(test_url)
    yield test_engine
    test_engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """A session inside a transaction that is rolled back after each test."""
    with engine.connect() as connection:
        transaction = connection.begin()
        # Commits inside the app become savepoints, so the outer rollback undoes everything.
        test_session = Session(bind=connection, join_transaction_mode="create_savepoint")
        yield test_session
        test_session.close()
        transaction.rollback()


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

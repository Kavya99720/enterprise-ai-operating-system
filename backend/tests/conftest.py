"""Shared test configuration.

Safety rules enforced here, before the application is imported:

* TEST_DATABASE_URL must be set, must differ from DATABASE_URL, and its
  database name must end in "_test". Otherwise the run is refused.
* The application's own DATABASE_URL is replaced with the test URL in this
  process, so no code path (including the app's engine) can reach the real
  database during a test run.
* The schema is built with `alembic upgrade head`.
* Every table is truncated before and after each test that uses the database.

Embeddings are replaced with a deterministic fake so no model is downloaded.
"""

import hashlib
import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"

sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.db_safety import (  # noqa: E402
    UnsafeDatabaseError,
    assert_engine_is_test_database,
    truncate_all_tables,
    validate_test_database_url,
)

try:
    TEST_DATABASE_URL = validate_test_database_url(
        settings.TEST_DATABASE_URL,
        settings.DATABASE_URL,
    )
except UnsafeDatabaseError as exc:
    raise pytest.UsageError(f"Refusing to run the tests: {exc}") from exc

# From here on, everything in this process uses the test database.
settings.DATABASE_URL = TEST_DATABASE_URL

TEST_API_KEY = "test-api-key-not-a-secret"
settings.API_KEY = TEST_API_KEY
settings.ALLOW_NO_AUTH = False
settings.LLM_PROVIDER = "mock"

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.models.agent import Agent  # noqa: E402,F401
from app.models.document import Document  # noqa: E402,F401
from app.models.document_chunk import DocumentChunk  # noqa: E402,F401
from app.models.execution import Execution  # noqa: E402,F401
from app.models.task import Task  # noqa: E402,F401

assert_engine_is_test_database(
    create_engine(TEST_DATABASE_URL)
)

test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
)

TestSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


def override_get_db():
    db = TestSessionLocal()

    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


class _FakeVector(list):
    def tolist(self):
        return list(self)


class _FakeEmbeddingModel:
    """Deterministic 384-dimensional vectors derived from a hash."""

    dimension = 384

    def embed(self, texts):
        for text in texts:
            digest = hashlib.sha256(text.encode("utf-8")).digest()

            yield _FakeVector(
                (digest[(index * 7) % len(digest)] / 255.0) - 0.5
                + (index % 5) * 0.001
                for index in range(self.dimension)
            )


@pytest.fixture(autouse=True)
def fake_embeddings(monkeypatch):
    from app.services import embedding_service

    monkeypatch.setattr(
        embedding_service,
        "get_embedding_model",
        lambda: _FakeEmbeddingModel(),
    )


@pytest.fixture(scope="session")
def migrated_test_database():
    from alembic import command
    from alembic.config import Config

    assert_engine_is_test_database(test_engine)

    config = Config(str(REPO_ROOT / "alembic.ini"))
    command.upgrade(config, "head")

    yield


@pytest.fixture
def clean_database(migrated_test_database):
    truncate_all_tables(test_engine, Base.metadata)

    yield

    truncate_all_tables(test_engine, Base.metadata)


@pytest.fixture
def client(clean_database):
    with TestClient(
        app,
        headers={"X-API-Key": TEST_API_KEY},
    ) as test_client:
        yield test_client


@pytest.fixture
def anonymous_client(clean_database):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db_session(clean_database):
    db = TestSessionLocal()

    try:
        yield db
    finally:
        db.close()


def pytest_sessionfinish(session, exitstatus):
    """Optionally turn skipped tests into a failed run (used by CI)."""
    if os.environ.get("FAIL_ON_SKIP") != "1":
        return

    reporter = session.config.pluginmanager.get_plugin("terminalreporter")

    if reporter is not None and reporter.stats.get("skipped"):
        print("\nFAIL_ON_SKIP=1: the run contains skipped tests.")
        session.exitstatus = 1

"""Shared helpers for the evaluation scripts.

Safety: the scripts delete everything in the database they connect to, so
they only ever use TEST_DATABASE_URL, and only after the same checks the
test suite uses (name ends in _test, differs from DATABASE_URL). The URL
comes from the environment or from the .env file through the application's
own settings; these scripts never open .env themselves.
"""

import json
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVAL_DIR.parent
BACKEND_DIR = REPO_ROOT / "backend"

sys.path.insert(0, str(BACKEND_DIR))

PLACEHOLDER_MARKER = "Status: NOT YET RUN"


def load_json(relative_path: str) -> dict:
    return json.loads(
        (EVAL_DIR / relative_path).read_text(encoding="utf-8")
    )


def normalize_text(text: str) -> str:
    return " ".join(text.lower().split())


def connect_test_database():
    """Point the application at the test database and empty it.

    Returns a SQLAlchemy session factory bound to the test database.
    """
    from app.core.config import settings
    from app.core.db_safety import (
        UnsafeDatabaseError,
        assert_engine_is_test_database,
        truncate_all_tables,
        validate_test_database_url,
    )

    try:
        url = validate_test_database_url(
            settings.TEST_DATABASE_URL,
            settings.DATABASE_URL,
        )
    except UnsafeDatabaseError as exc:
        raise SystemExit(f"Refusing to run: {exc}")

    # From here on, everything in this process uses the test database.
    settings.DATABASE_URL = url

    from sqlalchemy import inspect

    from app.core.database import Base, SessionLocal, engine
    from app.models.agent import Agent  # noqa: F401
    from app.models.document import Document  # noqa: F401
    from app.models.document_chunk import DocumentChunk  # noqa: F401
    from app.models.execution import Execution  # noqa: F401
    from app.models.task import Task  # noqa: F401

    assert_engine_is_test_database(engine)

    if "document_chunks" not in inspect(engine).get_table_names():
        raise SystemExit(
            "The test database has no tables yet. Run the test suite once "
            "(python -m pytest), which builds the schema with "
            "'alembic upgrade head' on the test database, then run this "
            "script again."
        )

    truncate_all_tables(engine, Base.metadata)

    return SessionLocal


def ingest_documents(db, directory: Path) -> dict[str, int]:
    """Ingest every .txt file in the directory through the real pipeline
    (chunking and the real embedding model). Returns filename -> id."""
    from app.services.document_service import create_document_from_file

    ids = {}

    for path in sorted(directory.glob("*.txt")):
        document = create_document_from_file(
            db,
            path.name,
            path.read_bytes(),
        )
        ids[path.name] = document.id

    return ids


def remove_stored_files(db) -> None:
    from app.models.document import Document
    from app.utils.file_storage import delete_document_file

    for document in db.query(Document).all():
        delete_document_file(document.storage_path)

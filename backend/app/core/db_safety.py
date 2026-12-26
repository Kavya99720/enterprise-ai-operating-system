"""Guards that keep tests and evaluation scripts away from a real database.

Anything that deletes data (the test suite, the evaluation scripts) must go
through these checks first.
"""

from sqlalchemy import MetaData
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.engine.url import URL
from sqlalchemy.exc import ArgumentError


TEST_DATABASE_SUFFIX = "_test"

_LOCAL_HOSTS = {"", "localhost", "127.0.0.1", "::1"}


class UnsafeDatabaseError(RuntimeError):
    """Raised when a destructive operation would not target a test database."""


def _identity(url: URL) -> tuple[str, int, str]:
    host = (url.host or "").lower()

    if host in _LOCAL_HOSTS:
        host = "localhost"

    return host, url.port or 5432, url.database or ""


def validate_test_database_url(
    test_database_url: str | None,
    database_url: str | None,
) -> str:
    """Return the test URL if it is safe to use, otherwise raise."""
    if not test_database_url or not test_database_url.strip():
        raise UnsafeDatabaseError(
            "TEST_DATABASE_URL is not set. Set it to a dedicated database "
            "whose name ends in '_test'."
        )

    try:
        test_url = make_url(test_database_url)
    except ArgumentError as exc:
        raise UnsafeDatabaseError(
            "TEST_DATABASE_URL is not a valid database URL."
        ) from exc

    database_name = test_url.database or ""

    if not database_name.endswith(TEST_DATABASE_SUFFIX):
        raise UnsafeDatabaseError(
            "The database name in TEST_DATABASE_URL must end in "
            f"'{TEST_DATABASE_SUFFIX}'."
        )

    if database_url and database_url.strip():
        try:
            real_url = make_url(database_url)
        except ArgumentError:
            real_url = None

        if (
            database_url.strip() == test_database_url.strip()
            or (
                real_url is not None
                and _identity(real_url) == _identity(test_url)
            )
        ):
            raise UnsafeDatabaseError(
                "TEST_DATABASE_URL points at the same database as "
                "DATABASE_URL."
            )

    return test_database_url


def assert_engine_is_test_database(engine: Engine) -> None:
    database_name = engine.url.database or ""

    if not database_name.endswith(TEST_DATABASE_SUFFIX):
        raise UnsafeDatabaseError(
            "Refusing to modify a database whose name does not end in "
            f"'{TEST_DATABASE_SUFFIX}'."
        )


def truncate_all_tables(
    engine: Engine,
    metadata: MetaData,
) -> None:
    """Empty every table in the metadata. Test databases only."""
    assert_engine_is_test_database(engine)

    if engine.dialect.name != "postgresql":
        raise UnsafeDatabaseError(
            "truncate_all_tables supports PostgreSQL only."
        )

    preparer = engine.dialect.identifier_preparer

    table_names = ", ".join(
        preparer.quote(table.name)
        for table in metadata.sorted_tables
    )

    if not table_names:
        return

    with engine.begin() as connection:
        connection.exec_driver_sql(
            f"TRUNCATE TABLE {table_names} RESTART IDENTITY CASCADE"
        )

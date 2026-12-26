import pytest
from sqlalchemy import create_engine

from app.core.db_safety import (
    UnsafeDatabaseError,
    assert_engine_is_test_database,
    validate_test_database_url,
)

REAL = "postgresql+psycopg://user:pw@localhost:5432/enterprise_ai_os"
TEST = "postgresql+psycopg://user:pw@localhost:5432/enterprise_ai_os_test"


def test_accepts_a_distinct_database_ending_in_test():
    assert validate_test_database_url(TEST, REAL) == TEST


def test_accepts_when_real_url_is_unset():
    assert validate_test_database_url(TEST, "") == TEST


@pytest.mark.parametrize("value", [None, "", "   "])
def test_refuses_when_test_url_is_unset(value):
    with pytest.raises(UnsafeDatabaseError, match="not set"):
        validate_test_database_url(value, REAL)


def test_refuses_name_without_test_suffix():
    with pytest.raises(UnsafeDatabaseError, match="must end in"):
        validate_test_database_url(REAL, "")


def test_refuses_when_equal_to_database_url():
    with pytest.raises(UnsafeDatabaseError, match="same database"):
        validate_test_database_url(TEST, TEST)


def test_refuses_same_database_with_different_host_spelling():
    real = "postgresql+psycopg://other:pw@127.0.0.1/enterprise_ai_os_test"

    with pytest.raises(UnsafeDatabaseError, match="same database"):
        validate_test_database_url(TEST, real)


def test_refuses_invalid_url():
    with pytest.raises(UnsafeDatabaseError, match="not a valid"):
        validate_test_database_url("not a url", REAL)


def test_engine_guard_rejects_non_test_database():
    engine = create_engine(REAL)

    with pytest.raises(UnsafeDatabaseError):
        assert_engine_is_test_database(engine)


def test_engine_guard_accepts_test_database():
    assert_engine_is_test_database(create_engine(TEST))

import pytest

from app.core.config import settings
from app.core.security import validate_auth_configuration


def test_health_and_root_do_not_need_a_key(anonymous_client):
    assert anonymous_client.get("/health").status_code == 200
    assert anonymous_client.get("/api/v1/health").status_code == 200
    assert anonymous_client.get("/").status_code == 200


def test_protected_endpoint_without_key_returns_401(anonymous_client):
    assert anonymous_client.get("/api/v1/tasks").status_code == 401


def test_protected_endpoint_with_wrong_key_returns_401(anonymous_client):
    response = anonymous_client.get(
        "/api/v1/tasks",
        headers={"X-API-Key": "wrong"},
    )

    assert response.status_code == 401


def test_protected_endpoint_with_correct_key_returns_200(client):
    assert client.get("/api/v1/tasks").status_code == 200


def test_non_ascii_key_is_rejected_not_crashed(anonymous_client):
    response = anonymous_client.get(
        "/api/v1/tasks",
        headers={"X-API-Key": "caf\u00e9".encode("utf-8")},
    )

    assert response.status_code == 401


def test_startup_refused_without_key_or_explicit_opt_out(monkeypatch):
    monkeypatch.setattr(settings, "API_KEY", "")
    monkeypatch.setattr(settings, "ALLOW_NO_AUTH", False)

    with pytest.raises(RuntimeError, match="API_KEY"):
        validate_auth_configuration()


def test_startup_allowed_with_explicit_opt_out(monkeypatch):
    monkeypatch.setattr(settings, "API_KEY", "")
    monkeypatch.setattr(settings, "ALLOW_NO_AUTH", True)

    validate_auth_configuration()


def test_startup_allowed_with_key(monkeypatch):
    monkeypatch.setattr(settings, "API_KEY", "abc")
    monkeypatch.setattr(settings, "ALLOW_NO_AUTH", False)

    validate_auth_configuration()


def test_cors_origins_come_from_settings(monkeypatch):
    monkeypatch.setattr(
        settings,
        "CORS_ORIGINS",
        " http://a.example , http://b.example ,",
    )

    assert settings.cors_origin_list == [
        "http://a.example",
        "http://b.example",
    ]

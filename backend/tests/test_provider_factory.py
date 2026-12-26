import pytest

from app.agents.providers.exceptions import ProviderConfigurationError
from app.agents.providers.factory import get_llm_provider
from app.agents.providers.groq import GroqProvider
from app.core.config import settings


def test_factory_returns_groq_provider(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "groq")
    # A dummy key: constructing the client makes no network call.
    monkeypatch.setattr(settings, "GROQ_API_KEY", "dummy-key-for-tests")

    provider = get_llm_provider()

    assert isinstance(provider, GroqProvider)


def test_factory_rejects_unsupported_provider(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "unsupported-provider")

    with pytest.raises(ProviderConfigurationError):
        get_llm_provider()


def test_groq_provider_requires_a_key(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")

    with pytest.raises(ProviderConfigurationError):
        get_llm_provider()

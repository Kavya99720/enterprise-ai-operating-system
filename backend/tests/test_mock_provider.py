from app.agents.providers.mock import MOCK_MARKER, MockLLMProvider


def test_mock_provider_is_short_labelled_and_deterministic():
    prompt = "Secret document text " * 100

    first = MockLLMProvider().generate(prompt)
    second = MockLLMProvider().generate(prompt)

    assert first == second
    assert first.startswith(MOCK_MARKER)
    assert "Secret document text" not in first
    assert len(first) < 400

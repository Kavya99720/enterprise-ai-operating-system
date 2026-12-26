from app.agents.providers.base import LLMProvider

MOCK_MARKER = "[MOCK LLM]"


class MockLLMProvider(LLMProvider):
    """Offline provider for development and tests.

    Returns a short, deterministic, clearly labelled message. It does not
    read the prompt, and it never calls a model.
    """

    def generate(
        self,
        prompt: str,
    ) -> str:
        return (
            f"{MOCK_MARKER} No language model was called. "
            "LLM_PROVIDER is set to 'mock', so this is a placeholder "
            f"result (prompt length: {len(prompt)} characters). "
            "Set LLM_PROVIDER=groq to get real answers."
        )

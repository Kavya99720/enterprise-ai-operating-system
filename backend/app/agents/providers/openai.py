from openai import OpenAI

from app.agents.providers.base import LLMProvider
from app.core.config import settings


class OpenAIProvider(LLMProvider):
    """OpenAI provider.

    UNTESTED: this provider has never been run against the real API by the
    project author. Treat it as a starting point.
    """

    def __init__(self):
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not configured.")

        self.client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            timeout=settings.LLM_TIMEOUT_SECONDS,
            max_retries=settings.LLM_MAX_RETRIES,
        )

    def generate(
        self,
        prompt: str,
    ) -> str:
        response = self.client.responses.create(
            model=settings.OPENAI_MODEL,
            input=prompt,
        )

        return response.output_text

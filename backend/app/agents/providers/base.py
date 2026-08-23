from abc import ABC, abstractmethod
from collections.abc import Iterator


class LLMProvider(ABC):
    @abstractmethod
    def generate(
        self,
        prompt: str,
    ) -> str:
        raise NotImplementedError

    def generate_stream(
        self,
        prompt: str,
    ) -> Iterator[str]:
        raise NotImplementedError(
            "Streaming is not supported by this provider."
        )

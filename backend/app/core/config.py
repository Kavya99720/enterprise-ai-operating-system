from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "Enterprise AI Operating System"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    DATABASE_URL: str = ""

    # Used only by the test suite and the evaluation scripts. The database
    # name must end in "_test" and must differ from DATABASE_URL.
    TEST_DATABASE_URL: str = ""

    # Authentication. A single shared key sent in the X-API-Key header.
    # The application refuses to start unless API_KEY is set or
    # ALLOW_NO_AUTH is explicitly true.
    API_KEY: str = ""
    ALLOW_NO_AUTH: bool = False

    # Comma-separated list of allowed browser origins.
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    LLM_PROVIDER: str = "mock"
    LLM_TIMEOUT_SECONDS: float = 60.0
    # One retry on connection errors, 408, 429 and 5xx (handled by the SDKs).
    LLM_MAX_RETRIES: int = 1

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-5-mini"

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # Upload limits.
    MAX_UPLOAD_BYTES: int = 10 * 1024 * 1024
    MAX_PDF_PAGES: int = 200
    MAX_EXTRACTED_CHARS: int = 1_000_000

    # Retrieval. Chosen on the development part of the evaluation set; see
    # eval/results/decisions.md. Set RETRIEVAL_MIN_SCORE=-1 to turn the
    # cutoff off.
    RETRIEVAL_MIN_SCORE: float | None = 0.53
    USE_QUERY_PREFIX: bool = True

    # A failed execution can be retried this many times.
    MAX_EXECUTION_RETRIES: int = 3

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("DATABASE_URL", "TEST_DATABASE_URL")
    @classmethod
    def _use_psycopg3_driver(cls, value: str) -> str:
        # A bare "postgresql://" URL makes SQLAlchemy load psycopg2. This
        # project installs psycopg (version 3), so select it explicitly.
        if value.startswith("postgresql://"):
            return "postgresql+psycopg://" + value[len("postgresql://"):]

        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]


settings = Settings()

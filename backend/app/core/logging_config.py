import logging

from app.core.config import settings


def configure_logging() -> None:
    """Basic logging setup.

    Rule for the whole code base: never log document text, prompts, task
    descriptions, or API keys. Log identifiers and error types only.
    """
    logging.basicConfig(
        level=getattr(
            logging,
            settings.LOG_LEVEL.upper(),
            logging.INFO,
        ),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

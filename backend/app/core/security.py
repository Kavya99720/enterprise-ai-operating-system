import hmac
import logging

from fastapi import Header, HTTPException, status

from app.core.config import settings


logger = logging.getLogger(__name__)


def validate_auth_configuration() -> None:
    """Refuse to start without an API key unless auth is explicitly off."""
    if settings.API_KEY:
        return

    if settings.ALLOW_NO_AUTH:
        logger.warning(
            "Authentication is disabled (ALLOW_NO_AUTH=true). "
            "Use this for local development only."
        )
        return

    raise RuntimeError(
        "API_KEY is not set. Set API_KEY, or set ALLOW_NO_AUTH=true to run "
        "without authentication (local development only)."
    )


def require_api_key(
    x_api_key: str | None = Header(default=None),
) -> None:
    expected = settings.API_KEY

    if not expected:
        if settings.ALLOW_NO_AUTH:
            return

        # Fail closed if the configuration check was bypassed.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured.",
        )

    supplied = x_api_key or ""

    if not hmac.compare_digest(
        supplied.encode("utf-8"),
        expected.encode("utf-8"),
    ):
        logger.warning("Rejected a request with a missing or invalid API key.")

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )

class ProviderConfigurationError(Exception):
    """Raised when the configured LLM provider is unsupported or invalid."""


def public_error_message(exc: Exception) -> str:
    """A client-safe description of a failure.

    The full error goes to the logs; clients only see this text, which never
    contains request details, prompts or secrets. Classification is a
    best-effort match on the exception class name so it works for any SDK.
    """
    if isinstance(exc, ProviderConfigurationError):
        return "The LLM provider is not configured correctly."

    name = type(exc).__name__.lower()

    if "timeout" in name:
        return "The LLM provider did not respond in time."

    if "ratelimit" in name:
        return "The LLM provider is rate limiting requests."

    if "connection" in name:
        return "The LLM provider could not be reached."

    if "auth" in name or "permission" in name:
        return "The LLM provider rejected the credentials."

    return "The agent could not complete the task."

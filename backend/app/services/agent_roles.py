"""Role detection shared by agent selection and agent prompts.

Matching is keyword-based and uses whole words/phrases only, so "plan" does
not match "explanation" and "rag" does not match "average".
"""

import re


RESEARCH = "research"
PLANNER = "planner"
EXECUTION = "execution"
OTHER = "other"


def normalize(value: str | None) -> str:
    if not value:
        return ""

    return " ".join(
        value.lower()
        .replace("-", " ")
        .replace("_", " ")
        .split()
    )


def contains_phrase(text: str, phrase: str) -> bool:
    """True if the phrase appears in the text as whole words."""
    return re.search(
        rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])",
        text,
    ) is not None


def contains_any(text: str, phrases) -> bool:
    return any(contains_phrase(text, phrase) for phrase in phrases)


def agent_type(agent) -> str:
    """Classify an agent by name, role and capabilities.

    Priority when several match: research, then planner, then execution.
    """
    name = normalize(agent.name)
    role = normalize(agent.role)
    capabilities = normalize(agent.capabilities)

    if (
        contains_phrase(name, "research")
        or contains_phrase(role, "research")
        or contains_phrase(capabilities, "research")
        or contains_phrase(capabilities, "rag")
    ):
        return RESEARCH

    if (
        contains_phrase(name, "planner")
        or contains_phrase(role, "planning")
        or contains_phrase(capabilities, "planning")
        or contains_phrase(capabilities, "workflow")
        or contains_phrase(capabilities, "orchestration")
    ):
        return PLANNER

    if (
        contains_phrase(name, "execution")
        or contains_phrase(role, "executor")
        or contains_phrase(capabilities, "analysis")
        or contains_phrase(capabilities, "task execution")
        or contains_phrase(capabilities, "summarization")
    ):
        return EXECUTION

    return OTHER

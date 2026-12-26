from collections.abc import Iterator

from app.agents.providers.base import LLMProvider
from app.agents.providers.factory import get_llm_provider
from app.models.agent import Agent
from app.models.task import Task
from app.services.agent_roles import (
    EXECUTION,
    PLANNER,
    RESEARCH,
    agent_type,
)


def get_provider() -> LLMProvider:
    return get_llm_provider()


def _get_role_instructions(agent: Agent) -> str:
    kind = agent_type(agent)

    if kind == RESEARCH:
        return (
            "You are operating as the Research Agent. "
            "Focus on research, evidence gathering, document retrieval, "
            "and evidence-based synthesis. When context is provided, "
            "identify the relevant evidence and synthesize it clearly. "
            "Do not invent facts or use information outside the supplied "
            "grounded context."
        )

    if kind == PLANNER:
        return (
            "You are operating as the Task Planner Agent. "
            "Focus on planning, workflow design, task decomposition, "
            "dependencies, sequencing, and actionable next steps. "
            "When answering from supplied context, keep every factual "
            "claim grounded in that context."
        )

    if kind == EXECUTION:
        return (
            "You are operating as the Task Execution Agent. "
            "Focus on analysis, execution-oriented reasoning, "
            "summarization, evaluation, and producing actionable results. "
            "When answering from supplied context, keep every factual "
            "claim grounded in that context."
        )

    return (
        "You are operating as a general-purpose enterprise AI agent. "
        "Complete the assigned task carefully and keep factual claims "
        "grounded in the supplied context."
    )


def _build_agent_prompt(
    agent: Agent,
    task: Task,
    prompt: str | None = None,
) -> str:
    role_instructions = _get_role_instructions(agent)

    agent_context = (
        "AGENT IDENTITY\n"
        f"Name: {agent.name}\n"
        f"Role: {agent.role}\n"
        f"Capabilities: {agent.capabilities or 'not specified'}\n\n"
        "AGENT BEHAVIOR\n"
        f"{role_instructions}\n\n"
    )

    if prompt is None:
        return (
            f"{agent_context}"
            "TASK\n"
            f"Title: {task.title}\n"
            f"Description: "
            f"{task.description or 'No description provided.'}\n\n"
            "Provide the best possible result for the task."
        )

    return (
        f"{agent_context}"
        "GROUNDED TASK INSTRUCTIONS\n"
        "The following prompt contains the authoritative "
        "grounding/context rules. Follow those rules exactly.\n\n"
        f"{prompt}"
    )


def run_agent(
    agent: Agent,
    task: Task,
    prompt: str | None = None,
) -> str:
    provider = get_provider()

    final_prompt = _build_agent_prompt(
        agent=agent,
        task=task,
        prompt=prompt,
    )

    return provider.generate(final_prompt)


def stream_agent(
    agent: Agent,
    task: Task,
    prompt: str | None = None,
) -> Iterator[str]:
    provider = get_provider()

    final_prompt = _build_agent_prompt(
        agent=agent,
        task=task,
        prompt=prompt,
    )

    yield from provider.generate_stream(final_prompt)

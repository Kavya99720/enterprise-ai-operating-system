from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.task import Task


def _normalize(value: str | None) -> str:
    if not value:
        return ""

    return " ".join(
        value.lower()
        .replace("-", " ")
        .replace("_", " ")
        .split()
    )


def _agent_type(agent: Agent) -> str:
    name = _normalize(agent.name)
    role = _normalize(agent.role)
    capabilities = _normalize(agent.capabilities)

    if (
        "research" in name
        or "research" in role
        or "research" in capabilities
        or "rag" in capabilities.split()
    ):
        return "research"

    if (
        "planner" in name
        or "planning" in role
        or "planning" in capabilities
        or "workflow" in capabilities
        or "orchestration" in capabilities
    ):
        return "planner"

    if (
        "execution" in name
        or "executor" in role
        or "analysis" in capabilities
        or "task execution" in capabilities
        or "summarization" in capabilities
    ):
        return "execution"

    return "other"


def _routing_score(
    agent: Agent,
    task_text: str,
) -> int:
    normalized_task = _normalize(task_text)
    agent_type = _agent_type(agent)

    research_phrases = {
        "research",
        "investigate",
        "investigation",
        "find information",
        "look up",
        "competitor",
        "competitors",
        "sources",
        "uploaded document",
        "uploaded documents",
        "knowledge base",
        "knowledgebase",
        "rag",
        "retrieval",
    }

    planning_phrases = {
        "plan",
        "planning",
        "execution plan",
        "project plan",
        "workflow",
        "work flow",
        "orchestration",
        "roadmap",
        "strategy",
        "step by step plan",
        "actionable next steps",
        "next steps",
        "decompose",
        "decomposition",
        "task decomposition",
    }

    execution_phrases = {
        "analyze",
        "analyse",
        "analysis",
        "execute",
        "summarize",
        "summarise",
        "summary",
        "calculate",
        "evaluate",
        "classify",
        "process",
    }

    # Planning intent gets highest priority.
    # This prevents phrases such as "execution plan"
    # from incorrectly routing to the execution agent.
    if agent_type == "planner":
        if any(
            phrase in normalized_task
            for phrase in planning_phrases
        ):
            return 130

        return 0

    # Research intent.
    if agent_type == "research":
        if any(
            phrase in normalized_task
            for phrase in research_phrases
        ):
            return 120

        return 0

    # Execution intent.
    if agent_type == "execution":
        if any(
            phrase in normalized_task
            for phrase in execution_phrases
        ):
            return 100

        return 0

    # Generic capability matching for other/custom agents.
    capabilities = [
        _normalize(capability)
        for capability in (agent.capabilities or "").split(",")
        if capability.strip()
    ]

    score = 0

    for capability in capabilities:
        if capability and capability in normalized_task:
            score += 20

        capability_tokens = set(capability.split())

        if capability_tokens:
            matched_tokens = capability_tokens.intersection(
                set(normalized_task.split())
            )
            score += len(matched_tokens) * 5

    return score


def select_agent(
    db: Session,
    task: Task,
) -> Agent | None:
    # Explicit assignment always wins when the assigned agent is active.
    if task.agent_id is not None:
        assigned_agent = db.scalar(
            select(Agent).where(
                Agent.id == task.agent_id,
                Agent.status == "active",
            )
        )

        if assigned_agent is not None:
            return assigned_agent

    task_text = f"{task.title} {task.description or ''}"

    agents = list(
        db.scalars(
            select(Agent).where(
                Agent.status == "active"
            )
        ).all()
    )

    if not agents:
        return None

    scored_agents = [
        (
            agent,
            _routing_score(
                agent=agent,
                task_text=task_text,
            ),
        )
        for agent in agents
    ]

    best_score = max(
        score
        for _, score in scored_agents
    )

    if best_score > 0:
        matching_agents = [
            agent
            for agent, score in scored_agents
            if score == best_score
        ]

        matching_agents.sort(
            key=lambda agent: (
                _normalize(agent.name),
                _normalize(agent.role),
            )
        )

        return matching_agents[0]

    # Safe general-purpose fallback.
    execution_agents = [
        agent
        for agent in agents
        if _agent_type(agent) == "execution"
    ]

    if execution_agents:
        execution_agents.sort(
            key=lambda agent: (
                _normalize(agent.name),
                _normalize(agent.role),
            )
        )
        return execution_agents[0]

    return None

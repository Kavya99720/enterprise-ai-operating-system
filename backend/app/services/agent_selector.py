"""Keyword-based agent routing.

How a task is routed (no machine learning is involved):

1. If the task has an assigned agent that is active, that agent is used.
2. Otherwise each active agent is scored from keyword/phrase lists matched
   as whole words against the task title and description:
     planner agents   130 if a planning phrase matches
     research agents  120 if a research phrase matches
     execution agents 100 if an execution phrase matches
     other agents     capability words found in the task (20 / 5 points)
   The highest score wins, so the priority order is planner, research,
   execution when several kinds of phrase appear in the same task. Ties are
   broken by agent name, then role.
3. If nothing matches, the first active execution agent (by name) is used
   as a general-purpose fallback. This fallback is logged.
"""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.task import Task
from app.services.agent_roles import (
    EXECUTION,
    PLANNER,
    RESEARCH,
    agent_type,
    contains_any,
    normalize,
)


logger = logging.getLogger(__name__)


RESEARCH_PHRASES = {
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

PLANNING_PHRASES = {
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

EXECUTION_PHRASES = {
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


def _routing_score(
    agent: Agent,
    task_text: str,
) -> int:
    normalized_task = normalize(task_text)
    kind = agent_type(agent)

    # Planning intent gets the highest priority. This prevents phrases such
    # as "execution plan" from routing to the execution agent.
    if kind == PLANNER:
        if contains_any(normalized_task, PLANNING_PHRASES):
            return 130

        return 0

    if kind == RESEARCH:
        if contains_any(normalized_task, RESEARCH_PHRASES):
            return 120

        return 0

    if kind == EXECUTION:
        if contains_any(normalized_task, EXECUTION_PHRASES):
            return 100

        return 0

    # Generic capability matching for other/custom agents.
    capabilities = [
        normalize(capability)
        for capability in (agent.capabilities or "").split(",")
        if capability.strip()
    ]

    task_words = set(normalized_task.split())
    score = 0

    for capability in capabilities:
        if capability and contains_any(normalized_task, {capability}):
            score += 20

        capability_tokens = set(capability.split())

        if capability_tokens:
            matched_tokens = capability_tokens.intersection(task_words)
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
                normalize(agent.name),
                normalize(agent.role),
            )
        )

        return matching_agents[0]

    # General-purpose fallback.
    execution_agents = [
        agent
        for agent in agents
        if agent_type(agent) == EXECUTION
    ]

    if execution_agents:
        execution_agents.sort(
            key=lambda agent: (
                normalize(agent.name),
                normalize(agent.role),
            )
        )

        logger.info(
            "No routing keywords matched task %s; falling back to the "
            "execution agent (agent id %s).",
            getattr(task, "id", None),
            execution_agents[0].id,
        )

        return execution_agents[0]

    logger.info(
        "No routing keywords matched task %s and no execution agent is "
        "available.",
        getattr(task, "id", None),
    )

    return None

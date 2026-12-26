from types import SimpleNamespace

from app.services.agent_roles import (
    OTHER,
    PLANNER,
    RESEARCH,
    agent_type,
    contains_phrase,
)
from app.services.agent_selector import select_agent
from unittest.mock import MagicMock


def agent(name, role, capabilities):
    return SimpleNamespace(
        id=1,
        name=name,
        role=role,
        capabilities=capabilities,
        status="active",
    )


def test_contains_phrase_uses_whole_words():
    assert contains_phrase("make a plan", "plan")
    assert not contains_phrase("an explanation of it", "plan")
    assert contains_phrase("use rag here", "rag")
    assert not contains_phrase("above average results", "rag")
    assert contains_phrase("find information now", "find information")


def test_rag_substring_does_not_make_an_agent_a_researcher():
    assert agent_type(agent("Stats", "Analyst", "average, storage")) == OTHER


def test_research_and_planner_detection():
    assert agent_type(agent("Research Agent", "Research", "")) == RESEARCH
    assert agent_type(agent("Helper", "Helper", "RAG")) == RESEARCH
    assert agent_type(agent("Task Planner", "x", "")) == PLANNER


def test_explanation_does_not_route_to_planner():
    db = MagicMock()
    planner = agent("Task Planner Agent", "Task Planning", "planning")
    planner.id = 1
    execution = agent("Task Execution Agent", "General Task Executor", "analysis")
    execution.id = 2

    db.scalar.return_value = None
    db.scalars.return_value.all.return_value = [planner, execution]

    task = SimpleNamespace(
        id=1,
        title="Write an explanation of the report",
        description="Analyze the numbers.",
        agent_id=None,
    )

    assert select_agent(db=db, task=task) is execution


def test_no_match_falls_back_to_execution_agent_and_logs(caplog):
    db = MagicMock()
    planner = agent("Task Planner Agent", "Task Planning", "planning")
    execution = agent("Task Execution Agent", "General Task Executor", "analysis")
    execution.id = 2

    db.scalar.return_value = None
    db.scalars.return_value.all.return_value = [planner, execution]

    task = SimpleNamespace(
        id=9,
        title="Draft a polite reply",
        description=None,
        agent_id=None,
    )

    with caplog.at_level("INFO"):
        assert select_agent(db=db, task=task) is execution

    assert "falling back" in caplog.text

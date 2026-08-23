from types import SimpleNamespace
from unittest.mock import MagicMock

from app.services.agent_selector import select_agent


def make_agent(
    agent_id,
    name,
    role,
    capabilities,
    status="active",
):
    return SimpleNamespace(
        id=agent_id,
        name=name,
        role=role,
        capabilities=capabilities,
        status=status,
    )


def setup_agents(db, agents):
    db.scalar.return_value = None
    db.scalars.return_value.all.return_value = agents


def test_select_agent_prefers_assigned_active_agent():
    db = MagicMock()

    task = SimpleNamespace(
        id=1,
        title="Analyze sales data",
        description="Use Python and SQL.",
        agent_id=10,
    )

    assigned_agent = make_agent(
        10,
        "Data Analyst",
        "Data Scientist",
        "Python, SQL",
    )

    db.scalar.return_value = assigned_agent

    result = select_agent(
        db=db,
        task=task,
    )

    assert result is assigned_agent
    assert result.id == 10
    assert result.status == "active"


def test_select_agent_matches_capabilities():
    db = MagicMock()

    task = SimpleNamespace(
        id=2,
        title="Build a machine learning model",
        description="Use Python and scikit-learn.",
        agent_id=None,
    )

    data_agent = make_agent(
        20,
        "Data Scientist",
        "ML Engineer",
        "Python, Machine Learning, scikit-learn",
    )

    report_agent = make_agent(
        30,
        "Report Agent",
        "Business Analyst",
        "Reporting, Documentation",
    )

    setup_agents(
        db,
        [
            data_agent,
            report_agent,
        ],
    )

    result = select_agent(
        db=db,
        task=task,
    )

    assert result is data_agent


def test_select_agent_ignores_inactive_assigned_agent():
    db = MagicMock()

    task = SimpleNamespace(
        id=3,
        title="Generate business report",
        description="Create documentation.",
        agent_id=40,
    )

    active_agent = make_agent(
        50,
        "Active Report Agent",
        "Business Analyst",
        "Reporting, Documentation",
    )

    db.scalar.return_value = None

    setup_agents(
        db,
        [
            active_agent,
        ],
    )

    result = select_agent(
        db=db,
        task=task,
    )

    assert result is active_agent
    assert result.id == 50
    assert result.status == "active"


def test_select_agent_routes_research_task_to_research_agent():
    db = MagicMock()

    task = SimpleNamespace(
        id=4,
        title="Research the company's competitors",
        description="Find information about the major competitors.",
        agent_id=None,
    )

    planner = make_agent(
        1,
        "Task Planner Agent",
        "Task Planning",
        "task, planning, workflow, orchestration",
    )

    execution = make_agent(
        6,
        "Task Execution Agent",
        "General Task Executor",
        "task execution, analysis, summarization",
    )

    research = make_agent(
        37,
        "Research Agent",
        "Research",
        "research, summarization, RAG",
    )

    setup_agents(
        db,
        [
            planner,
            execution,
            research,
        ],
    )

    result = select_agent(
        db=db,
        task=task,
    )

    assert result is research
    assert result.name == "Research Agent"


def test_select_agent_routes_document_research_to_research_agent():
    db = MagicMock()

    task = SimpleNamespace(
        id=5,
        title="Find information from uploaded documents",
        description="Use the knowledge base to answer the question.",
        agent_id=None,
    )

    planner = make_agent(
        1,
        "Task Planner Agent",
        "Task Planning",
        "task, planning, workflow, orchestration",
    )

    execution = make_agent(
        6,
        "Task Execution Agent",
        "General Task Executor",
        "task execution, analysis, summarization",
    )

    research = make_agent(
        37,
        "Research Agent",
        "Research",
        "research, summarization, RAG",
    )

    setup_agents(
        db,
        [
            planner,
            execution,
            research,
        ],
    )

    result = select_agent(
        db=db,
        task=task,
    )

    assert result is research


def test_select_agent_routes_planning_task_to_planner_agent():
    db = MagicMock()

    task = SimpleNamespace(
        id=6,
        title="Create an execution plan",
        description="Plan a workflow for this project.",
        agent_id=None,
    )

    planner = make_agent(
        1,
        "Task Planner Agent",
        "Task Planning",
        "task, planning, workflow, orchestration",
    )

    execution = make_agent(
        6,
        "Task Execution Agent",
        "General Task Executor",
        "task execution, analysis, summarization",
    )

    research = make_agent(
        37,
        "Research Agent",
        "Research",
        "research, summarization, RAG",
    )

    setup_agents(
        db,
        [
            planner,
            execution,
            research,
        ],
    )

    result = select_agent(
        db=db,
        task=task,
    )

    assert result is planner
    assert result.name == "Task Planner Agent"


def test_select_agent_routes_analysis_task_to_execution_agent():
    db = MagicMock()

    task = SimpleNamespace(
        id=7,
        title="Analyze this data",
        description="Evaluate the results and explain the findings.",
        agent_id=None,
    )

    planner = make_agent(
        1,
        "Task Planner Agent",
        "Task Planning",
        "task, planning, workflow, orchestration",
    )

    execution = make_agent(
        6,
        "Task Execution Agent",
        "General Task Executor",
        "task execution, analysis, summarization",
    )

    research = make_agent(
        37,
        "Research Agent",
        "Research",
        "research, summarization, RAG",
    )

    setup_agents(
        db,
        [
            planner,
            execution,
            research,
        ],
    )

    result = select_agent(
        db=db,
        task=task,
    )

    assert result is execution
    assert result.name == "Task Execution Agent"


def test_select_agent_routes_summarization_to_execution_agent():
    db = MagicMock()

    task = SimpleNamespace(
        id=8,
        title="Summarize this report",
        description="Provide a concise summary of the report.",
        agent_id=None,
    )

    planner = make_agent(
        1,
        "Task Planner Agent",
        "Task Planning",
        "task, planning, workflow, orchestration",
    )

    execution = make_agent(
        6,
        "Task Execution Agent",
        "General Task Executor",
        "task execution, analysis, summarization",
    )

    research = make_agent(
        37,
        "Research Agent",
        "Research",
        "research, summarization, RAG",
    )

    setup_agents(
        db,
        [
            planner,
            execution,
            research,
        ],
    )

    result = select_agent(
        db=db,
        task=task,
    )

    assert result is execution
    assert result.name == "Task Execution Agent"


def test_select_agent_unknown_task_uses_execution_agent_fallback():
    db = MagicMock()

    task = SimpleNamespace(
        id=9,
        title="Prepare the quarterly presentation",
        description="Create slides for the team meeting.",
        agent_id=None,
    )

    planner = make_agent(
        1,
        "Task Planner Agent",
        "Task Planning",
        "task, planning, workflow, orchestration",
    )

    execution = make_agent(
        6,
        "Task Execution Agent",
        "General Task Executor",
        "task execution, analysis, summarization",
    )

    research = make_agent(
        37,
        "Research Agent",
        "Research",
        "research, summarization, RAG",
    )

    setup_agents(
        db,
        [
            planner,
            execution,
            research,
        ],
    )

    result = select_agent(
        db=db,
        task=task,
    )

    assert result is execution
    assert result.name == "Task Execution Agent"

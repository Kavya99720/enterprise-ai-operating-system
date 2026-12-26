from types import SimpleNamespace
from unittest.mock import MagicMock

from app.models.agent import Agent
from app.models.task import Task
from app.repositories import task_repository
from app.services import execution_service


def make_fixtures(monkeypatch, task_status="pending", claim_result=True):
    """Fake repositories and collaborators for execute_task."""
    db = MagicMock()

    task = SimpleNamespace(
        id=1,
        title="Analyze sales data",
        description="Find the top products.",
        status=task_status,
        agent_id=None,
    )

    agent = SimpleNamespace(
        id=10,
        name="Data Analyst",
        role="Data Scientist",
        capabilities="Python, SQL",
    )

    execution = SimpleNamespace(
        id=100,
        task_id=1,
        agent_id=10,
        status="pending",
        result=None,
        started_at=None,
        completed_at=None,
    )

    monkeypatch.setattr(
        execution_service.task_repository,
        "get_task",
        lambda db, task_id: task,
    )

    monkeypatch.setattr(
        execution_service,
        "select_agent",
        lambda db, task: agent,
    )

    def claim(db, task, agent_id):
        if not claim_result:
            task.status = "running"
            return False

        task.status = "running"
        task.agent_id = agent_id
        return True

    monkeypatch.setattr(
        execution_service.task_repository,
        "claim_task_for_execution",
        claim,
    )

    monkeypatch.setattr(
        execution_service.execution_repository,
        "create_execution",
        lambda db, task_id, agent_id: execution,
    )

    def update_execution(
        db,
        execution,
        status=None,
        result=None,
        completed_at=None,
    ):
        if status is not None:
            execution.status = status
        if result is not None:
            execution.result = result
        if completed_at is not None:
            execution.completed_at = completed_at
        return execution

    monkeypatch.setattr(
        execution_service.execution_repository,
        "update_execution",
        update_execution,
    )

    def update_task(db, task, status=None, agent_id=None):
        if status is not None:
            task.status = status
        if agent_id is not None:
            task.agent_id = agent_id
        return task

    monkeypatch.setattr(
        execution_service.task_repository,
        "update_task",
        update_task,
    )

    return db, task, agent, execution


def test_execute_task_success(monkeypatch):
    db, task, agent, execution = make_fixtures(monkeypatch)

    sources = [
        {"source": 1, "document_id": 5, "chunk_index": 0, "score": 0.95},
    ]

    monkeypatch.setattr(
        execution_service,
        "build_context_with_sources",
        lambda db, query, top_k=5: (
            '<source id="1">\n'
            "The top products are Product A and Product B.\n"
            "</source>",
            sources,
        ),
    )

    captured_prompt = {}

    def fake_run_agent(agent, task, prompt=None):
        captured_prompt["prompt"] = prompt
        return "Sales analysis completed."

    monkeypatch.setattr(execution_service, "run_agent", fake_run_agent)

    result = execution_service.execute_task(db=db, task_id=1)

    assert result["success"] is True
    assert result["status"] == "completed"
    assert result["result"] == "Sales analysis completed."
    assert result["task_id"] == 1
    assert result["agent_id"] == 10
    assert result["agent_name"] == "Data Analyst"
    assert result["sources"] == sources
    assert task.status == "completed"
    assert task.agent_id == 10
    assert execution.status == "completed"
    assert execution.completed_at is not None

    prompt = captured_prompt["prompt"]
    assert "Analyze sales data" in prompt
    assert "Find the top products." in prompt
    assert "Product A and Product B" in prompt
    assert "source of truth" in prompt
    assert "Do not invent" in prompt
    assert "0.95" not in prompt


def test_execute_task_failure_is_sanitised_and_rolled_back(
    monkeypatch, caplog
):
    db, task, agent, execution = make_fixtures(monkeypatch)

    monkeypatch.setattr(
        execution_service,
        "build_context_with_sources",
        lambda db, query, top_k=5: ("", []),
    )

    def failing_run_agent(agent, task, prompt=None):
        raise RuntimeError("secret-token-123 request body ...")

    monkeypatch.setattr(execution_service, "run_agent", failing_run_agent)

    with caplog.at_level("ERROR"):
        result = execution_service.execute_task(db=db, task_id=1)

    assert result["success"] is False
    assert result["message"] == "Agent execution failed."
    assert result["status"] == "failed"
    assert "secret-token-123" not in result["result"]
    assert result["result"] == "The agent could not complete the task."
    assert result["execution_id"] == 100
    assert result["task_id"] == 1
    assert result["agent_id"] == 10
    assert task.status == "failed"
    assert execution.status == "failed"
    assert execution.completed_at is not None
    db.rollback.assert_called()

    # The full error is available in the logs.
    assert "secret-token-123" in caplog.text


def test_execute_task_refuses_when_claim_is_lost(monkeypatch):
    db, task, agent, execution = make_fixtures(
        monkeypatch,
        claim_result=False,
    )

    called = []

    monkeypatch.setattr(
        execution_service,
        "run_agent",
        lambda agent, task, prompt=None: called.append(1),
    )

    result = execution_service.execute_task(db=db, task_id=1)

    assert result["success"] is False
    assert result["message"] == "Task is already running."
    assert called == []


def test_execute_task_rejects_completed_task(monkeypatch):
    db, task, agent, execution = make_fixtures(
        monkeypatch,
        task_status="completed",
    )

    result = execution_service.execute_task(db=db, task_id=1)

    assert result["success"] is False
    assert result["status"] == "completed"


def test_retry_execution_retries_failed_execution(monkeypatch):
    db = MagicMock()

    execution = SimpleNamespace(
        id=300,
        task_id=3,
        agent_id=30,
        status="failed",
        result="Previous failure",
    )

    task = SimpleNamespace(
        id=3,
        title="Retry AI task",
        description="Retry the failed task.",
        status="failed",
        agent_id=30,
    )

    monkeypatch.setattr(
        execution_service.execution_repository,
        "get_execution",
        lambda db, execution_id: execution,
    )

    monkeypatch.setattr(
        execution_service.task_repository,
        "get_task",
        lambda db, task_id: task,
    )

    monkeypatch.setattr(
        execution_service.execution_repository,
        "count_executions",
        lambda db, task_id: 2,
    )

    retry_result = {
        "success": True,
        "message": "Task executed successfully.",
        "execution_id": 301,
        "task_id": 3,
        "status": "completed",
        "result": "Retry succeeded.",
    }

    monkeypatch.setattr(
        execution_service,
        "execute_task",
        lambda db, task_id: retry_result,
    )

    result = execution_service.retry_execution(db=db, execution_id=300)

    assert result == retry_result


def test_retry_execution_stops_at_the_retry_limit(monkeypatch):
    db = MagicMock()

    execution = SimpleNamespace(id=1, task_id=3, status="failed")
    task = SimpleNamespace(id=3, status="failed")

    monkeypatch.setattr(
        execution_service.execution_repository,
        "get_execution",
        lambda db, execution_id: execution,
    )
    monkeypatch.setattr(
        execution_service.task_repository,
        "get_task",
        lambda db, task_id: task,
    )
    # One original run plus three retries.
    monkeypatch.setattr(
        execution_service.execution_repository,
        "count_executions",
        lambda db, task_id: 4,
    )
    monkeypatch.setattr(
        execution_service,
        "execute_task",
        lambda db, task_id: (_ for _ in ()).throw(AssertionError),
    )

    result = execution_service.retry_execution(db=db, execution_id=1)

    assert result["success"] is False
    assert "Retry limit reached" in result["message"]


def test_retry_execution_refuses_when_task_is_not_failed(monkeypatch):
    db = MagicMock()

    execution = SimpleNamespace(id=1, task_id=3, status="failed")
    task = SimpleNamespace(id=3, status="running")

    monkeypatch.setattr(
        execution_service.execution_repository,
        "get_execution",
        lambda db, execution_id: execution,
    )
    monkeypatch.setattr(
        execution_service.task_repository,
        "get_task",
        lambda db, task_id: task,
    )

    result = execution_service.retry_execution(db=db, execution_id=1)

    assert result["success"] is False
    assert "not in a failed state" in result["message"]


def test_claim_task_for_execution_succeeds_only_once(db_session):
    agent = Agent(name="Claim Test Agent", role="tester")
    db_session.add(agent)
    db_session.commit()
    db_session.refresh(agent)

    task = Task(title="Claim me")
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    first = task_repository.claim_task_for_execution(
        db_session, task, agent.id
    )
    second = task_repository.claim_task_for_execution(
        db_session, task, agent.id
    )

    assert first is True
    assert second is False
    assert task.status == "running"
    assert task.agent_id == agent.id

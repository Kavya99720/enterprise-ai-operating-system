import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.agents.agent_runner import run_agent
from app.agents.providers.exceptions import public_error_message
from app.core.config import settings
from app.repositories import execution_repository
from app.repositories import task_repository
from app.services.agent_selector import select_agent
from app.services.rag_service import (
    build_context_with_sources,
    build_rag_prompt,
    build_task_query,
)


logger = logging.getLogger(__name__)


def _build_execution_prompt(
    task,
    context: str,
) -> str:
    question = build_task_query(task)

    context = context.strip() if context else ""

    if context:
        return build_rag_prompt(
            question=question,
            context=context,
        )

    return (
        "You are an enterprise AI agent executing a user task.\n\n"
        "TASK:\n"
        f"{question}\n\n"
        "INSTRUCTIONS:\n"
        "Complete the task using the task title, description, and your "
        "assigned agent role.\n"
        "Provide a useful, direct, and actionable answer.\n"
        "Do not claim that the answer cannot be determined merely because "
        "no document context was retrieved.\n"
        "If the task asks for planning, create a structured plan.\n"
        "If the task asks for analysis, perform the analysis.\n"
        "If the task asks for summarization, summarize the supplied task "
        "information.\n"
        "If the task asks for execution-oriented steps, provide clear "
        "actionable steps.\n"
        "Do not invent specific facts that are not present in the task.\n\n"
        "Answer:"
    )


def _safe_rollback(db: Session) -> None:
    try:
        db.rollback()
    except Exception:
        logger.exception("Database rollback failed.")


def _mark_failed(
    db: Session,
    task,
    execution,
    public_message: str,
):
    """Record a failure. Never raises; returns the execution if updated."""
    _safe_rollback(db)

    completed_at = datetime.now(timezone.utc)

    try:
        if execution is not None:
            execution = execution_repository.update_execution(
                db=db,
                execution=execution,
                status="failed",
                result=public_message,
                completed_at=completed_at,
            )

        task_repository.update_task(
            db=db,
            task=task,
            status="failed",
        )

    except Exception:
        _safe_rollback(db)
        logger.exception(
            "Could not record the failure of task %s.",
            getattr(task, "id", None),
        )

    return execution


def _run_response(
    task,
    agent,
    execution,
    success: bool,
    message: str,
    sources,
):
    return {
        "success": success,
        "message": message,
        "execution_id": execution.id,
        "task_id": task.id,
        "agent_id": agent.id,
        "agent_name": agent.name,
        "agent_role": agent.role,
        "status": execution.status,
        "result": execution.result,
        "started_at": execution.started_at,
        "completed_at": execution.completed_at,
        "sources": sources,
    }


def execute_task(
    db: Session,
    task_id: int,
):
    task = task_repository.get_task(
        db=db,
        task_id=task_id,
    )

    if task is None:
        return None

    if task.status == "running":
        return {
            "success": False,
            "message": "Task is already running.",
            "task_id": task.id,
            "status": "running",
        }

    if task.status == "completed":
        return {
            "success": False,
            "message": "Task has already been completed.",
            "task_id": task.id,
            "status": "completed",
        }

    agent = select_agent(
        db=db,
        task=task,
    )

    if agent is None:
        return {
            "success": False,
            "message": "No active agent available for this task.",
            "task_id": task.id,
        }

    # Atomic claim: only one concurrent request can move the task to
    # "running". It also records the selected agent on the task.
    claimed = task_repository.claim_task_for_execution(
        db=db,
        task=task,
        agent_id=agent.id,
    )

    if not claimed:
        current_status = task.status

        return {
            "success": False,
            "message": (
                "Task has already been completed."
                if current_status == "completed"
                else "Task is already running."
            ),
            "task_id": task.id,
            "status": current_status,
        }

    execution = None
    sources = None

    try:
        execution = execution_repository.create_execution(
            db=db,
            task_id=task.id,
            agent_id=agent.id,
        )

        execution = execution_repository.update_execution(
            db=db,
            execution=execution,
            status="running",
        )

        context, sources = build_context_with_sources(
            db=db,
            query=build_task_query(task),
            top_k=5,
        )

        execution_prompt = _build_execution_prompt(
            task=task,
            context=context,
        )

        result = run_agent(
            agent=agent,
            task=task,
            prompt=execution_prompt,
        )

        completed_at = datetime.now(timezone.utc)

        execution = execution_repository.update_execution(
            db=db,
            execution=execution,
            status="completed",
            result=result,
            completed_at=completed_at,
        )

        task_repository.update_task(
            db=db,
            task=task,
            status="completed",
        )

        return _run_response(
            task=task,
            agent=agent,
            execution=execution,
            success=True,
            message="Task executed successfully.",
            sources=sources,
        )

    except Exception as exc:
        # Full detail goes to the log only; the client gets a short,
        # sanitised message. Prompts and document text are never logged.
        logger.error(
            "Execution failed for task %s (execution %s): %s: %s",
            task.id,
            getattr(execution, "id", None),
            type(exc).__name__,
            exc,
        )

        execution = _mark_failed(
            db=db,
            task=task,
            execution=execution,
            public_message=public_error_message(exc),
        )

        if execution is None:
            # The execution record was never created; there is nothing to
            # return, so surface the error.
            raise

        return _run_response(
            task=task,
            agent=agent,
            execution=execution,
            success=False,
            message="Agent execution failed.",
            sources=sources,
        )


def retry_execution(
    db: Session,
    execution_id: int,
):
    execution = execution_repository.get_execution(
        db=db,
        execution_id=execution_id,
    )

    if execution is None:
        return None

    if execution.status != "failed":
        return {
            "success": False,
            "message": "Only failed executions can be retried.",
            "execution_id": execution.id,
            "status": execution.status,
        }

    task = task_repository.get_task(
        db=db,
        task_id=execution.task_id,
    )

    if task is None:
        return {
            "success": False,
            "message": "Task associated with execution was not found.",
            "execution_id": execution.id,
        }

    # A newer retry may already be running or have succeeded.
    if task.status != "failed":
        return {
            "success": False,
            "message": (
                "The task is not in a failed state, so it cannot be "
                f"retried (current status: {task.status})."
            ),
            "execution_id": execution.id,
            "status": task.status,
        }

    attempts = execution_repository.count_executions(
        db=db,
        task_id=task.id,
    )

    retries_used = max(attempts - 1, 0)

    if retries_used >= settings.MAX_EXECUTION_RETRIES:
        return {
            "success": False,
            "message": (
                "Retry limit reached: this task has already been retried "
                f"{settings.MAX_EXECUTION_RETRIES} times."
            ),
            "execution_id": execution.id,
        }

    # Each retry is a new execution record. execute_task claims the task
    # atomically, so a failed task can be retried without resetting it.
    return execute_task(
        db=db,
        task_id=execution.task_id,
    )


def get_execution(
    db: Session,
    execution_id: int,
):
    return execution_repository.get_execution(
        db=db,
        execution_id=execution_id,
    )


def get_executions(
    db: Session,
    task_id: int | None = None,
    status: str | None = None,
):
    executions = execution_repository.get_executions(
        db=db,
        task_id=task_id,
        status=status,
    )

    return {
        "total": len(executions),
        "executions": executions,
    }

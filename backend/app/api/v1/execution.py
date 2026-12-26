from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.execution import (
    ExecutionListResponse,
    ExecutionResponse,
    ExecutionRunResponse,
)
from app.services import execution_service


router = APIRouter(
    prefix="/execution",
    tags=["Execution"],
)


def _failed_run_response(result: dict) -> JSONResponse:
    """HTTP 500 whose body is the execution record (sanitised message)."""
    body = ExecutionRunResponse(**result)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=jsonable_encoder(body),
    )


@router.post(
    "/tasks/{task_id}",
    status_code=status.HTTP_201_CREATED,
    response_model=ExecutionRunResponse,
)
def execute_task(
    task_id: int,
    db: Session = Depends(get_db),
):
    result = execution_service.execute_task(
        db=db,
        task_id=task_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )

    if result.get("success") is False:
        if result.get("status") == "failed":
            return _failed_run_response(result)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["message"],
        )

    return result


@router.post(
    "/{execution_id}/retry",
    status_code=status.HTTP_201_CREATED,
    response_model=ExecutionRunResponse,
)
def retry_execution(
    execution_id: int,
    db: Session = Depends(get_db),
):
    result = execution_service.retry_execution(
        db=db,
        execution_id=execution_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Execution not found",
        )

    if result.get("success") is False:
        if (
            result.get("status") == "failed"
            and result.get("agent_id") is not None
        ):
            return _failed_run_response(result)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["message"],
        )

    return result


@router.get(
    "/{execution_id}",
    response_model=ExecutionResponse,
)
def get_execution(
    execution_id: int,
    db: Session = Depends(get_db),
):
    execution = execution_service.get_execution(
        db=db,
        execution_id=execution_id,
    )

    if execution is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Execution not found",
        )

    return execution


@router.get(
    "",
    response_model=ExecutionListResponse,
)
def get_executions(
    task_id: int | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    return execution_service.get_executions(
        db=db,
        task_id=task_id,
        status=status,
    )

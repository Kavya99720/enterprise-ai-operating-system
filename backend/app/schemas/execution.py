from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ExecutionCreate(BaseModel):
    task_id: int
    agent_id: int


class ExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    agent_id: int
    status: str
    result: str | None
    started_at: datetime
    completed_at: datetime | None


class SourceReference(BaseModel):
    """A retrieved chunk used as context, with its similarity score.

    Returned only in the run response; it is not stored.
    """

    source: int
    document_id: int | None = None
    chunk_index: int | None = None
    score: float


class ExecutionRunResponse(BaseModel):
    success: bool
    message: str
    execution_id: int | None = None
    task_id: int
    agent_id: int | None = None
    agent_name: str | None = None
    agent_role: str | None = None
    status: str | None = None
    result: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    sources: list[SourceReference] | None = None


class ExecutionListResponse(BaseModel):
    total: int
    executions: list[ExecutionResponse]

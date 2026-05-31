from datetime import UTC, datetime

from pydantic import BaseModel
from sqlmodel import Field, SQLModel


class WorkflowJob(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    job_name: str = Field(index=True)
    job_type: str = Field(index=True)
    payload_json: str = Field(default="{}")
    status: str = Field(default="pending", index=True)
    attempts: int = Field(default=0)
    max_retries: int = Field(default=1)
    last_error: str | None = None
    result_json: str = Field(default="{}")
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class JobCreate(BaseModel):
    job_name: str
    job_type: str
    payload: dict[str, object] = {}
    max_retries: int = 1


class JobRunResult(BaseModel):
    job_id: int
    job_name: str
    job_type: str
    status: str
    attempts: int
    result: dict[str, object]
    error: str | None = None


class WorkflowSummary(BaseModel):
    total_jobs: int
    pending_jobs: int
    running_jobs: int
    completed_jobs: int
    failed_jobs: int
    total_attempts: int
    average_attempts: float
    success_rate: float
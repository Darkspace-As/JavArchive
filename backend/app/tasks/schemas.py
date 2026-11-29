from datetime import datetime
from typing import Literal
from uuid import UUID

from javarchive_sdk import StrictModel
from pydantic import Field

TaskStatus = Literal["pending", "running", "succeeded", "failed", "cancelled"]


class TaskInput(StrictModel):
    source_id: UUID
    identifier: str | None = Field(default=None, min_length=1, max_length=160)


class TaskOutput(StrictModel):
    id: UUID
    source_id: UUID
    source_name: str
    identifier: str | None
    status: TaskStatus
    trigger: Literal['manual', 'scheduled']
    attempts: int
    available_at: datetime
    produced: int
    created: int
    skipped: int
    updated: int
    conflicts: int
    error: str | None
    error_code: str | None
    retry_of: UUID | None
    last_attempt_at: datetime | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class TaskEvent(StrictModel):
    id: UUID
    task_id: UUID
    event: str
    attempt: int
    message: str
    created_at: datetime

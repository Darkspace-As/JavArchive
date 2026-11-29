from datetime import datetime
from typing import Literal
from uuid import UUID

from javarchive_sdk import StrictModel
from pydantic import Field

TaskStatus = Literal["pending", "running", "succeeded", "failed"]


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
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None

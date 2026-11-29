from datetime import datetime
from uuid import UUID

from javarchive_sdk import StrictModel
from pydantic import Field


class ScheduleInput(StrictModel):
    enabled: bool = False
    interval_seconds: int = Field(default=3600, ge=60, le=604800)


class ScheduleOutput(ScheduleInput):
    source_id: UUID
    next_run_at: datetime | None
    last_dispatch_at: datetime | None
    last_status: str | None

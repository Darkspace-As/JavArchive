"""Bounded aggregate host report; never read archives or keys."""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Report(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1] = Field(alias="schema")
    checked_at: datetime
    outcome: Literal["success", "failed", "inventory"]
    schedule_hours: int | None = Field(ge=1, le=168)
    count: int = Field(ge=0, le=1000000)
    verified_count: int = Field(ge=0, le=1000000)
    encrypted_count: int = Field(ge=0, le=1000000)
    total_bytes: int = Field(ge=0, le=2**63-1)
    latest: datetime | None


def read_report(path=None):
    if path is None and not os.getenv("JAVARCHIVE_BACKUP_STATUS"):
        return {"state": "not_configured", "report": None}
    path = Path(path or os.environ["JAVARCHIVE_BACKUP_STATUS"])
    try:
        if path.is_symlink() or not path.is_file():
            return {"state": "unavailable", "report": None}
        with path.open("rb") as stream:
            raw = stream.read(8193)
        if len(raw) > 8192:
            raise ValueError("Oversized report")
        report = Report.model_validate(json.loads(raw))
        if not report.encrypted_count <= report.verified_count <= report.count:
            raise ValueError("Invalid counts")
        return {"state": "reported", "report": report.model_dump(mode="json", by_alias=True)}
    except (OSError, ValueError, ValidationError):
        return {"state": "invalid", "report": None}

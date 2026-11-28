from datetime import date, datetime
from typing import Annotated
from uuid import UUID
import unicodedata

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250)]


def normalize(value: str) -> str:
    return unicodedata.normalize("NFKC", value).strip().casefold()


class RefInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name

    @field_validator("name")
    @classmethod
    def validate_key(cls, value):
        if not 1 <= len(normalize(value)) <= 500:
            raise ValueError("Invalid normalized name")
        return value


class RefOutput(RefInput):
    id: UUID
    created_at: datetime


class WorkInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    namespace: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    identifier: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    release_date: date | None = None
    duration_minutes: int | None = Field(default=None, gt=0, le=100000)
    description: str | None = Field(default=None, max_length=20000)
    studio_id: UUID | None = None
    publisher_id: UUID | None = None
    series_id: UUID | None = None
    source_id: UUID | None = None
    source_reference: str | None = Field(default=None, max_length=500)
    people_ids: list[UUID] = Field(default_factory=list, max_length=100)
    tag_ids: list[UUID] = Field(default_factory=list, max_length=100)

    @field_validator("namespace", "identifier")
    @classmethod
    def canonicalize(cls, value, info):
        value = normalize(value)
        limit = 80 if info.field_name == "namespace" else 160
        if not 1 <= len(value) <= limit:
            raise ValueError("Invalid normalized identifier")
        return value

    @field_validator("people_ids", "tag_ids")
    @classmethod
    def unique_ids(cls, values):
        return sorted(set(values))


class WorkOutput(WorkInput):
    id: UUID
    archived: bool
    created_at: datetime
    updated_at: datetime


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    works: list[WorkInput] = Field(max_length=500)


class ImportResult(BaseModel):
    created: int
    skipped: int


class HistoryOutput(BaseModel):
    id: UUID
    action: str
    snapshot: dict
    created_at: datetime

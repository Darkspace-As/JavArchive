from datetime import datetime
from typing import Literal
from uuid import UUID

from javarchive_sdk import CollectionMode, OptionalField, StrictModel
from pydantic import Field, model_validator


class SourceInput(StrictModel):
    name: str = Field(min_length=1, max_length=250)
    plugin_id: str = Field(min_length=1, max_length=80)
    enabled: bool = False
    authorized: bool = False
    authorization_note: str = Field(default="", max_length=500)
    mode: CollectionMode = "full"
    fields: list[OptionalField] = Field(default_factory=list, max_length=4)
    config: dict = Field(default_factory=dict)
    priority: int = Field(default=50, ge=0, le=100)
    merge_policy: Literal['fill_only', 'priority'] = 'fill_only'
    min_interval_seconds: int = Field(default=60, ge=15, le=86400)

    @model_validator(mode="after")
    def check_authorization(self):
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("Name required")
        if self.enabled and (not self.authorized or not self.authorization_note.strip()):
            raise ValueError("Authorization confirmation and note required")
        if len(self.fields) != len(set(self.fields)):
            raise ValueError("Duplicate fields")
        return self


class SourceOutput(SourceInput):
    id: UUID
    last_preview_at: datetime | None
    last_collection_at: datetime | None
    sync_cursor: str | None
    sync_key: str | None
    last_status: str | None
    created_at: datetime


class PreviewInput(StrictModel):
    identifier: str | None = Field(default=None, min_length=1, max_length=160)


class PreviewResult(StrictModel):
    produced: int
    works: list[dict]
    offline: bool

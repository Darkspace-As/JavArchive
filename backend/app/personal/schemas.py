from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from javarchive_sdk import StrictModel
from pydantic import Field, StringConstraints, field_validator

from app.catalog.schemas import normalize

WatchStatus = Literal["untracked", "planned", "watching", "watched", "dropped"]
FollowKind = Literal["people", "studios", "series"]
Tag = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
CollectionName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class RecordInput(StrictModel):
    favorite: bool = False
    rating: int | None = Field(default=None, ge=1, le=10)
    watch_status: WatchStatus = "untracked"
    note: str | None = Field(default=None, max_length=10000)
    personal_tags: list[Tag] = Field(default_factory=list, max_length=30)
    revision: UUID | None = None

    @field_validator("personal_tags")
    @classmethod
    def unique_tags(cls, tags):
        seen = set()
        result = []
        for tag in tags:
            key = normalize(tag)
            if not key:
                raise ValueError("Empty normalized tag")
            if key not in seen:
                seen.add(key)
                result.append(tag)
        return result


class RecordOutput(RecordInput):
    work_id: UUID
    updated_at: datetime | None


class CollectionInput(StrictModel):
    name: CollectionName
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("name")
    @classmethod
    def valid_name(cls, name):
        if not 1 <= len(normalize(name)) <= 300:
            raise ValueError("Invalid normalized collection name")
        return name


class CollectionOutput(CollectionInput):
    id: UUID
    created_at: datetime
    count: int


class Toggle(StrictModel):
    enabled: bool


class ViewingInput(StrictModel):
    viewed_on: date


class ViewingOutput(ViewingInput):
    id: UUID


class ViewingPage(StrictModel):
    count: int
    last_viewed_on: date | None
    items: list[ViewingOutput]

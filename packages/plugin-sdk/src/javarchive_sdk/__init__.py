"""Versioned contract for trusted catalog metadata plugins."""
from datetime import date
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

SDK_VERSION = 1
ENTRY_GROUP = "javarchive.plugins"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Manifest(StrictModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9_.-]{2,79}$")
    name: str = Field(min_length=1, max_length=100)
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    sdk_version: Literal[1] = 1
    kind: Literal["importer", "provider", "normalizer"]
    description: str = Field(max_length=500)
    permissions: list[Literal["metadata:propose"]] = Field(
        default_factory=lambda: ["metadata:propose"], max_length=1
    )


class WorkDraft(StrictModel):
    namespace: str = Field(min_length=1, max_length=80)
    identifier: str = Field(min_length=1, max_length=160)
    title: str = Field(min_length=1, max_length=500)
    release_date: date | None = None
    duration_minutes: int | None = Field(default=None, gt=0, le=100000)
    description: str | None = Field(default=None, max_length=20000)
    source_reference: str | None = Field(default=None, max_length=500)


class PluginResult(StrictModel):
    works: list[WorkDraft] = Field(max_length=500)


class Plugin(Protocol):
    manifest: Manifest
    config_model: type[BaseModel]
    input_model: type[BaseModel]

    def run(self, config: BaseModel, payload: BaseModel) -> PluginResult: ...

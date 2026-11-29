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
    kind: Literal["importer", "provider", "normalizer", "exporter"]
    min_core_version: str = Field(default="0.0.0", pattern=r"^\d{1,4}\.\d{1,4}\.\d{1,4}$")
    max_core_version_exclusive: str | None = Field(default=None, pattern=r"^\d{1,4}\.\d{1,4}\.\d{1,4}$")
    description: str = Field(max_length=500)
    permissions: list[Literal["metadata:propose", "network:approved-feed"]] = Field(
        default_factory=lambda: ["metadata:propose"], max_length=2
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
    next_cursor: str | None = Field(default=None, min_length=1, max_length=500)


class Plugin(Protocol):
    manifest: Manifest
    config_model: type[BaseModel]
    input_model: type[BaseModel]

    def run(self, config: BaseModel, payload: BaseModel) -> PluginResult: ...


CollectionMode = Literal["full", "incremental", "lookup", "repair"]
OptionalField = Literal["release_date", "duration_minutes", "description", "source_reference"]


class ProviderCapabilities(StrictModel):
    """Additive SDK 1.1 contract; only declare implemented modes."""
    modes: list[CollectionMode] = Field(min_length=1, max_length=4)
    fields: list[OptionalField] = Field(default_factory=list, max_length=4)
    offline: bool = True


class ProviderRequest(StrictModel):
    mode: CollectionMode = "full"
    identifier: str | None = Field(default=None, min_length=1, max_length=160)
    cursor: str | None = Field(default=None, min_length=1, max_length=500)

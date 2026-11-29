from typing import Literal
from uuid import UUID
from datetime import datetime

import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from app.catalog.tables import plugin_runs
from app.catalog import search
from javarchive_sdk import WorkDraft
from app.plugins import service
from app.plugins.registry import discover
from app.security.auth import DB

router = APIRouter(prefix="/plugins")


class Configuration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool
    config: dict = Field(default_factory=dict)


class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    approved: bool
    fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    payload: dict = Field(default_factory=dict)
    mode: Literal["preview", "import"] = "preview"


class ExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(default=100, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=1000000)


class RunResult(BaseModel):
    run_id: UUID
    produced: int
    created: int
    skipped: int
    works: list[dict]


class RunLog(BaseModel):
    id: UUID
    plugin_id: str
    plugin_version: str
    mode: str
    status: str
    produced: int
    created: int
    skipped: int
    error: str | None
    started_at: datetime
    finished_at: datetime | None


@router.get("")
def list_plugins(db: DB):
    return [service.describe(db, plugin) for plugin in discover().values()]


@router.put("/{plugin_id}/config")
def configure(plugin_id: str, body: Configuration, db: DB):
    return service.configure(db, plugin_id, body.enabled, body.config)


@router.put("/{plugin_id}/approval")
def approve(plugin_id: str, body: Approval, db: DB):
    return service.approve(db, plugin_id, body.approved, body.fingerprint)


@router.post("/{plugin_id}/run", response_model=RunResult)
def run(plugin_id: str, body: RunRequest, db: DB):
    return service.run(db, plugin_id, body.payload, body.mode)


@router.post("/{plugin_id}/export", response_model=RunResult)
def export(plugin_id: str, body: ExportRequest, db: DB):
    plugin = service.lookup(plugin_id)
    if plugin.manifest.kind != "exporter":
        raise HTTPException(409, "Exporter required")
    rows = search.page(db, search.Filters(sort="id"), body.limit, body.offset)
    payload = {"works": [row.model_dump(mode="json", include=set(WorkDraft.model_fields))
                         for row in rows]}
    return service.run(db, plugin_id, payload, "preview")


@router.get("/{plugin_id}/runs", response_model=list[RunLog])
def history(plugin_id: str, db: DB, limit: int = Query(30, ge=1, le=100),
            offset: int = Query(0, ge=0)):
    return db.execute(sa.select(plugin_runs).where(
        plugin_runs.c.plugin_id == plugin_id
    ).order_by(plugin_runs.c.started_at.desc(), plugin_runs.c.id).limit(limit).offset(offset)
    ).mappings().all()

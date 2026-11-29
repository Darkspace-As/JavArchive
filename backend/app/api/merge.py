from datetime import datetime
from typing import Literal
from uuid import UUID

import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, Query
from pydantic import Field, ValidationError
from sqlalchemy.exc import SQLAlchemyError
from javarchive_sdk import StrictModel

from app.catalog import merge, provenance, service as catalog, tables as t
from app.security.auth import DB

router = APIRouter()
FieldName = Literal["title", "release_date", "duration_minutes", "description", "source_reference"]
Status = Literal["pending", "accepted", "rejected"]


class LockInput(StrictModel):
    locked: bool


class ReviewInput(StrictModel):
    decision: Literal["accept", "reject"]


class FieldState(StrictModel):
    work_id: UUID
    field: FieldName
    origin: str
    source_profile_id: UUID | None
    task_id: UUID | None
    priority: int | None
    locked: bool
    revision: UUID | None
    updated_at: datetime | None


class Conflict(StrictModel):
    id: UUID
    work_id: UUID
    field: FieldName
    source_profile_id: UUID
    source_name: str
    task_id: UUID
    current_value: str | int | None
    proposed_value: str | int
    reason: str
    status: Status
    created_at: datetime
    resolved_at: datetime | None


@router.get("/works/{work_id}/provenance", response_model=list[FieldState])
def fields(work_id: UUID, db: DB):
    return list(provenance.states(db, catalog.get_work(db, work_id)).values())


@router.put("/works/{work_id}/provenance/{field}", response_model=FieldState)
def lock_field(work_id: UUID, field: FieldName, body: LockInput, db: DB):
    return merge.set_lock(db, work_id, field, body.locked)


@router.get("/merge-conflicts", response_model=list[Conflict])
def conflicts(db: DB, status: Status = "pending", work_id: UUID | None = None,
              field: FieldName | None = None, source_id: UUID | None = None,
              limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0)):
    table = t.merge_conflicts
    public = [c for c in table.c if c.name not in ("fingerprint", "base_token")]
    stmt = sa.select(*public, t.source_profiles.c.name.label("source_name")).join(
        t.source_profiles, table.c.source_profile_id == t.source_profiles.c.id
    ).where(table.c.status == status)
    if field:
        stmt = stmt.where(table.c.field == field)
    if source_id:
        stmt = stmt.where(table.c.source_profile_id == source_id)
    if work_id:
        stmt = stmt.where(table.c.work_id == work_id)
    return db.execute(stmt.order_by(table.c.created_at.desc(), table.c.id)
                      .limit(limit).offset(offset)).mappings().all()


@router.post("/merge-conflicts/{conflict_id}/resolve")
def resolve(conflict_id: UUID, body: ReviewInput, db: DB):
    return merge.resolve(db, conflict_id, body.decision == "accept")


class BulkReview(ReviewInput):
    ids: list[UUID] = Field(min_length=1, max_length=20)


@router.post("/merge-conflicts/bulk-resolve")
def bulk_resolve(body: BulkReview, db: DB):
    results = []
    for conflict_id in dict.fromkeys(body.ids):
        try:
            result = merge.resolve(db, conflict_id, body.decision == "accept")
            results.append({**result, "ok": True})
        except HTTPException as exc:
            db.rollback()
            results.append({"id": conflict_id, "ok": False, "error": exc.detail})
        except (ValidationError, SQLAlchemyError):
            db.rollback()
            results.append({"id": conflict_id, "ok": False, "error": "Review validation or database operation failed"})
    return {"results": results}

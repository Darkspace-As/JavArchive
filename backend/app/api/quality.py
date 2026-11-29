"""Read-only catalog health and collection statistics."""
from datetime import timedelta
from typing import Literal

import sqlalchemy as sa
from fastapi import APIRouter, Query

from app.catalog import tables as t
from app.security.auth import DB
from app.tasks.service import utc

router = APIRouter(prefix="/quality")
Missing = Literal["release_date", "duration_minutes", "description", "source_reference"]


def missing(field):
    column = t.works.c[field]
    return sa.or_(column.is_(None), sa.func.trim(column) == "") if field in (
        "description", "source_reference") else column.is_(None)


def active():
    return t.works.c.archived.is_(False)


def duplicate_groups():
    return sa.select(t.work_identifiers.c.value.label("identifier"),
                     sa.func.count().label("count")).select_from(t.work_identifiers.join(t.works, t.work_identifiers.c.work_id == t.works.c.id)).where(active()).group_by(
        t.work_identifiers.c.value).having(sa.func.count() > 1)


@router.get("/summary")
def summary(db: DB):
    def count(condition):
        return db.scalar(sa.select(sa.func.count()).select_from(t.works).where(active(), condition))
    return {"works": count(sa.true()),
            "missing": {field: count(missing(field)) for field in
                        ("release_date", "duration_minutes", "description", "source_reference")},
            "duplicate_candidate_groups": db.scalar(sa.select(sa.func.count()).select_from(
                duplicate_groups().subquery())),
            "pending_conflicts": db.scalar(sa.select(sa.func.count()).select_from(
                t.merge_conflicts).where(t.merge_conflicts.c.status == "pending"))}


@router.get("/missing")
def missing_records(db: DB, field: Missing, limit: int = Query(30, ge=1, le=100),
                    offset: int = Query(0, ge=0)):
    return [dict(row) for row in db.execute(sa.select(t.works.c.id, t.works.c.title,
                      t.work_identifiers.c.namespace, t.work_identifiers.c.value.label("identifier"))
                      .select_from(t.works.join(t.work_identifiers, t.works.c.id == t.work_identifiers.c.work_id))
                      .where(active(), missing(field))
                      .order_by(t.works.c.id).limit(limit).offset(offset)).mappings()]


@router.get("/duplicates")
def duplicates(db: DB, limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0)):
    return [dict(row) for row in db.execute(duplicate_groups().order_by(t.work_identifiers.c.value)
                      .limit(limit).offset(offset)).mappings()]


@router.get("/collection")
def collection(db: DB, days: int = Query(30, ge=1, le=365),
               limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)):
    tasks = t.collection_tasks
    statuses = ("pending", "running", "succeeded", "failed", "cancelled")
    counters = [sa.func.sum(sa.case((tasks.c.status == status, 1), else_=0)).label(status)
                for status in statuses]
    stmt = sa.select(tasks.c.source_id, t.source_profiles.c.name, *counters).select_from(
        tasks.join(t.source_profiles, tasks.c.source_id == t.source_profiles.c.id)
    ).where(tasks.c.created_at >= utc()-timedelta(days=days)).group_by(
        tasks.c.source_id, t.source_profiles.c.name
    ).order_by(t.source_profiles.c.name, tasks.c.source_id).limit(limit).offset(offset)
    result = [dict(row) for row in db.execute(stmt).mappings()]
    for item in result:
        finished = item["succeeded"] + item["failed"]
        item["success_rate"] = item["succeeded"] / finished if finished else None
    return result

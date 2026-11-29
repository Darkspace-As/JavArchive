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
                     sa.func.count().label("count")).join(t.works).where(active()).group_by(
        t.work_identifiers.c.value).having(sa.func.count() > 1)


@router.get("/summary")
def summary(db: DB):
    count = lambda condition: db.scalar(sa.select(sa.func.count()).select_from(
        t.works).where(active(), condition))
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
    return db.execute(sa.select(t.works.c.id, t.works.c.title,
                      t.work_identifiers.c.namespace, t.work_identifiers.c.value.label("identifier"))
                      .join(t.work_identifiers).where(active(), missing(field))
                      .order_by(t.works.c.id).limit(limit).offset(offset)).mappings().all()


@router.get("/duplicates")
def duplicates(db: DB, limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0)):
    return db.execute(duplicate_groups().order_by(t.work_identifiers.c.value)
                      .limit(limit).offset(offset)).mappings().all()


@router.get("/collection")
def collection(db: DB, days: int = Query(30, ge=1, le=365),
               limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)):
    tasks = t.collection_tasks
    rows = db.execute(sa.select(tasks.c.source_id, t.source_profiles.c.name,
        tasks.c.status, sa.func.count().label("count")).join(t.source_profiles).where(
        tasks.c.created_at >= utc()-timedelta(days=days)).group_by(
        tasks.c.source_id, t.source_profiles.c.name, tasks.c.status)).mappings().all()
    grouped = {}
    for row in rows:
        item = grouped.setdefault(str(row["source_id"]), {
            "source_id": row["source_id"], "name": row["name"],
            "pending": 0, "running": 0, "succeeded": 0, "failed": 0, "cancelled": 0})
        item[row["status"]] = row["count"]
    result = sorted(grouped.values(), key=lambda x: (x["name"], str(x["source_id"])))
    for item in result:
        finished = item["succeeded"] + item["failed"]
        item["success_rate"] = item["succeeded"] / finished if finished else None
    return result[offset:offset+limit]

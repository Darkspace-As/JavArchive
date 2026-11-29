"""Fixed-interval scheduling with persistent due times and atomic dispatch."""
from datetime import timedelta

import sqlalchemy as sa
from fastapi import HTTPException

from app.catalog.tables import collection_schedules as schedules, source_profiles
from app.sources import service as sources
from app.tasks import service as tasks


def get(db, source_id):
    row = db.execute(sa.select(schedules).where(
        schedules.c.source_id == source_id)).mappings().one_or_none()
    return dict(row) if row else {
        "source_id": source_id, "enabled": False, "interval_seconds": 3600,
        "next_run_at": None, "last_dispatch_at": None, "last_status": None,
    }


def configure(db, source_id, body):
    source = sources.get(db, source_id, lock=True)
    if body.enabled:
        if source["mode"] not in ("full", "incremental"):
            raise HTTPException(422, "Only full and incremental modes can be scheduled")
        tasks.validate(db, source, None)
        if body.interval_seconds < source["min_interval_seconds"]:
            raise HTTPException(422, "Schedule must respect source minimum interval")
    values = body.model_dump()
    values["next_run_at"] = (tasks.utc() + timedelta(seconds=body.interval_seconds)
                             if body.enabled else None)
    update = db.execute(schedules.update().where(schedules.c.source_id == source_id)
                        .values(**values))
    if update.rowcount == 0:
        db.execute(schedules.insert().values(source_id=source_id, **values))
    db.commit()
    return get(db, source_id)


def dispatch_due(db, now=None):
    now = tasks.utc(now)
    candidates = list(db.scalars(sa.select(schedules.c.source_id).where(
        schedules.c.enabled.is_(True), schedules.c.next_run_at <= now
    ).order_by(schedules.c.next_run_at).limit(100)))
    db.rollback()
    dispatched = 0
    for source_id in candidates:
        # Lock order matches source configuration and manual enqueue.
        source = db.execute(sa.select(source_profiles).where(
            source_profiles.c.id == source_id).with_for_update(
                skip_locked=True)).mappings().one_or_none()
        if source is None:
            db.rollback()
            continue
        row = db.execute(sa.select(schedules).where(
            schedules.c.source_id == source_id).with_for_update()).mappings().one_or_none()
        if not row or not row["enabled"] or not row["next_run_at"] or (
                tasks.utc(row["next_run_at"]) > now):
            db.rollback()
            continue
        outcome = "queued"
        try:
            if source["mode"] not in ("full", "incremental"):
                raise HTTPException(422, "Unsupported scheduled mode")
            if row["interval_seconds"] < source["min_interval_seconds"]:
                raise HTTPException(422, "Interval no longer valid")
            tasks.enqueue_locked(db, source, None, trigger="scheduled")
            dispatched += 1
        except HTTPException as exc:
            outcome = ("active_task" if exc.detail == "Source already has an active task"
                       else "source_unavailable")
        db.execute(schedules.update().where(schedules.c.source_id == source_id).values(
            next_run_at=now+timedelta(seconds=row["interval_seconds"]),
            last_dispatch_at=now, last_status=outcome))
        db.commit()
    return dispatched

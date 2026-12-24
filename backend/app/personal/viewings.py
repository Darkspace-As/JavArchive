"""Explicit local diary; separate from metadata, status and browsing history."""
import sqlalchemy as sa
from fastapi import HTTPException

from app.catalog import tables as t
from app.personal.service import commit, require_row

viewings = t.personal_viewings


def list_viewings(db, work_id, limit, offset):
    require_row(db, t.works, work_id)
    condition = viewings.c.work_id == work_id
    count, last = db.execute(sa.select(
        sa.func.count(), sa.func.max(viewings.c.viewed_on)
    ).where(condition)).one()
    stmt = sa.select(viewings.c.id, viewings.c.viewed_on).where(condition).order_by(
        viewings.c.viewed_on.desc(), viewings.c.id).limit(limit).offset(offset)
    return {"count": count, "last_viewed_on": last,
            "items": [dict(row) for row in db.execute(stmt).mappings()]}


def put_viewing(db, work_id, viewing_id, body):
    # Serialize writes for this work on PostgreSQL; a UUID makes retries idempotent.
    require_row(db, t.works, work_id, lock=True)
    condition = sa.and_(viewings.c.work_id == work_id, viewings.c.id == viewing_id)
    existing = db.execute(sa.select(viewings.c.viewed_on).where(condition)).scalar_one_or_none()
    if existing is not None and existing != body.viewed_on:
        raise HTTPException(409, "Viewing entry already exists with a different date")
    if existing is None:
        db.execute(viewings.insert().values(
            work_id=work_id, id=viewing_id, viewed_on=body.viewed_on))
    commit(db)
    return {"id": viewing_id, "viewed_on": body.viewed_on}


def delete_viewing(db, work_id, viewing_id):
    require_row(db, t.works, work_id, lock=True)
    db.execute(viewings.delete().where(viewings.c.work_id == work_id,
                                       viewings.c.id == viewing_id))
    commit(db)

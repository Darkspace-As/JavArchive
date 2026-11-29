"""Field ownership. Existing untracked nonempty values are protected by default."""
import hashlib
import json
from uuid import uuid4

import sqlalchemy as sa

from app.catalog import tables as t

FIELDS = ("title", "release_date", "duration_minutes", "description", "source_reference")


def missing(value):
    return value is None or (isinstance(value, str) and not value.strip())


def digest(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, ensure_ascii=False,
                                     default=str).encode()).hexdigest()


def states(db, work):
    known = {r["field"]: dict(r) for r in db.execute(sa.select(t.field_provenance).where(
        t.field_provenance.c.work_id == work.id)).mappings()}
    result = {}
    for field in FIELDS:
        state = known.get(field)
        if state is None:
            state = {"work_id": work.id, "field": field, "origin": "legacy",
                     "source_profile_id": None, "task_id": None, "priority": None,
                     "locked": not missing(getattr(work, field)),
                     "revision": None, "updated_at": None}
        result[field] = state
    return result


def token(work, field, state):
    return digest([work.namespace, work.identifier, work.model_dump(mode="json")[field],
                   state["revision"]])


def write(db, work_id, field, *, origin, locked, source_profile_id=None,
          task_id=None, priority=None):
    values = dict(origin=origin, locked=locked, source_profile_id=source_profile_id,
                  task_id=task_id, priority=priority, revision=uuid4(), updated_at=sa.func.now())
    table = t.field_provenance
    stmt = table.update().where(table.c.work_id == work_id, table.c.field == field)
    if db.execute(stmt.values(**values)).rowcount == 0:
        db.execute(table.insert().values(work_id=work_id, field=field, **values))


def mark_manual(db, work, previous):
    for field in FIELDS:
        value = getattr(work, field)
        changed = not missing(value) if previous is None else value != getattr(previous, field)
        if changed:
            write(db, work.id, field, origin="manual", locked=True)

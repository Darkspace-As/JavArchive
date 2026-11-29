"""Merge only explicitly selected, validated scalar metadata; never guess identities."""
from uuid import uuid4

import sqlalchemy as sa
from fastapi import HTTPException

from app.catalog import provenance as p, service as catalog, tables as t
from app.catalog.schemas import WorkInput


def queue_conflict(db, work, field, state, proposed, source, task_id, reason):
    current = work.model_dump(mode="json")[field]
    base = p.token(work, field, state)
    fingerprint = p.digest([str(work.id), field, str(source["id"]), base, proposed])
    table = t.merge_conflicts
    if db.scalar(sa.select(table.c.id).where(table.c.fingerprint == fingerprint)):
        return 0
    db.execute(table.insert().values(
        id=uuid4(), work_id=work.id, field=field, source_profile_id=source["id"],
        task_id=task_id, current_value=current, proposed_value=proposed, base_token=base,
        fingerprint=fingerprint, reason=reason, status="pending"))
    return 1


def provider_state(db, work_id, field, source, task_id):
    p.write(db, work_id, field, origin="provider", locked=False,
            source_profile_id=source["id"], task_id=task_id, priority=source["priority"])


def merge_batch(db, records, source, task_id):
    counts = dict(created=0, updated=0, skipped=0, conflicts=0)
    for data in records:
        work_id = catalog.find_identifier(db, data)
        incoming = data.model_dump(mode="json")
        fields = ["title", *source["fields"]]
        if work_id is None:
            work = catalog.put_work(db, data, track_manual=False, history_context={
                "source_profile_id": str(source["id"]), "task_id": str(task_id),
                "fields": [field for field in fields if not p.missing(incoming[field])],
            })
            for field in fields:
                if not p.missing(incoming[field]):
                    provider_state(db, work.id, field, source, task_id)
            counts["created"] += 1
            continue
        work = catalog.get_work(db, work_id, lock=True)
        # Recheck identity after waiting for a concurrent manual edit.
        if (work.namespace, work.identifier) != (data.namespace, data.identifier):
            raise HTTPException(409, "Identifier changed during merge")
        if work.archived:
            counts["skipped"] += 1
            continue
        states = p.states(db, work)
        old = work.model_dump(mode="json")
        patch = {}
        for field in fields:
            value, previous, state = incoming[field], old[field], states[field]
            if p.missing(value) or value == previous:
                continue
            if state["locked"]:
                reason = "locked"
            elif p.missing(previous):
                patch[field] = getattr(data, field)
                continue
            elif source["merge_policy"] != "priority":
                reason = "fill_only"
            elif (state["source_profile_id"] == source["id"] or state["priority"] is None
                  or source["priority"] > state["priority"]):
                patch[field] = getattr(data, field)
                continue
            else:
                reason = "priority"
            counts["conflicts"] += queue_conflict(
                db, work, field, state, value, source, task_id, reason)
        if patch:
            db.execute(t.works.update().where(t.works.c.id == work_id).values(
                **patch, updated_at=sa.func.now()))
            for field in patch:
                provider_state(db, work_id, field, source, task_id)
            catalog.record_history(db, catalog.get_work(db, work_id), "merge", {
                "source_profile_id": str(source["id"]), "task_id": str(task_id),
                "fields": list(patch), "priority": source["priority"],
            })
            counts["updated"] += 1
        else:
            counts["skipped"] += 1
    return counts


def set_lock(db, work_id, field, locked):
    work = catalog.get_work(db, work_id, lock=True)
    if work.archived:
        raise HTTPException(409, "Archived work is read-only")
    state = p.states(db, work)[field]
    if state["locked"] != locked:
        p.write(db, work_id, field, origin=state["origin"], locked=locked,
                source_profile_id=state["source_profile_id"], task_id=state["task_id"],
                priority=state["priority"])
        catalog.record_history(db, work, "lock" if locked else "unlock", {"field": field})
    db.commit()
    return p.states(db, work)[field]


def resolve(db, conflict_id, accept):
    table = t.merge_conflicts
    work_id = db.scalar(sa.select(table.c.work_id).where(table.c.id == conflict_id))
    if work_id is None:
        raise HTTPException(404, "Conflict not found")
    work = catalog.get_work(db, work_id, lock=True)
    row = db.execute(sa.select(table).where(table.c.id == conflict_id)
                     .with_for_update()).mappings().one()
    if row["status"] != "pending":
        raise HTTPException(409, "Conflict already resolved")
    field = row["field"]
    if accept:
        if work.archived or p.token(work, field, p.states(db, work)[field]) != row["base_token"]:
            raise HTTPException(409, "Conflict is stale; reject it and review a new proposal")
        # Validate the proposed value against the current full catalog model.
        data = work.model_dump(include=set(WorkInput.model_fields))
        data[field] = row["proposed_value"]
        validated = WorkInput.model_validate(data)
        db.execute(t.works.update().where(t.works.c.id == work_id).values(
            **{field: getattr(validated, field)}, updated_at=sa.func.now()))
        p.write(db, work_id, field, origin="review", locked=True,
                source_profile_id=row["source_profile_id"], task_id=row["task_id"])
        catalog.record_history(db, catalog.get_work(db, work_id), "review_accept", {
            "field": field, "conflict_id": str(conflict_id),
            "source_profile_id": str(row["source_profile_id"]), "task_id": str(row["task_id"]),
        })
    status = "accepted" if accept else "rejected"
    db.execute(table.update().where(table.c.id == conflict_id).values(
        status=status, resolved_at=sa.func.now()))
    db.commit()
    return {"id": conflict_id, "status": status}

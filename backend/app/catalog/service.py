from uuid import uuid4

import sqlalchemy as sa
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.catalog import tables as t
from app.catalog.provenance import mark_manual
from app.catalog.schemas import WorkOutput


def conflict():
    return HTTPException(409, "Duplicate identifier, reference constraint or concurrent write")


def save_transaction(db):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise conflict() from exc


def find_identifier(db, data):
    return db.execute(sa.select(t.work_identifiers.c.work_id).where(
        t.work_identifiers.c.namespace == data.namespace,
        t.work_identifiers.c.value == data.identifier,
    )).scalar_one_or_none()


def get_work(db, work_id, lock=False):
    query = sa.select(t.works).where(t.works.c.id == work_id)
    if lock:
        query = query.with_for_update()
    row = db.execute(query).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Work not found")
    identifier = db.execute(sa.select(t.work_identifiers).where(
        t.work_identifiers.c.work_id == work_id
    )).mappings().one()
    result = dict(row)
    result.update(namespace=identifier["namespace"], identifier=identifier["value"])
    for name, table in (("people_ids", t.work_people), ("tag_ids", t.work_tags)):
        result[name] = list(db.scalars(sa.select(table.c.entity_id).where(
            table.c.work_id == work_id
        ).order_by(table.c.entity_id)))
    return WorkOutput.model_validate(result)


def record_history(db, work, action, context=None):
    snapshot = work.model_dump(mode="json")
    if context is not None:
        snapshot["_context"] = context
    db.execute(t.metadata_history.insert().values(
        id=uuid4(), work_id=work.id, action=action, snapshot=snapshot
    ))


def put_work(db, data, work_id=None, *, track_manual=True, history_context=None):
    current = None
    creating = work_id is None
    match = find_identifier(db, data)
    if match is not None and (creating or match != work_id):
        raise HTTPException(409, "Identifier already exists")
    if creating:
        work_id = uuid4()
    else:
        current = get_work(db, work_id, lock=True)
        if current.archived:
            raise HTTPException(409, "Archived work is read-only")
    fields = data.model_dump(exclude={"namespace", "identifier", "people_ids", "tag_ids"})
    for key, ref in (
        ("studio_id", t.studios), ("publisher_id", t.publishers),
        ("series_id", t.series), ("source_id", t.sources),
    ):
        if fields[key] and db.scalar(sa.select(ref.c.id).where(ref.c.id == fields[key])) is None:
            raise HTTPException(422, f"Unknown {key}")
    for ids, ref in ((data.people_ids, t.people), (data.tag_ids, t.tags)):
        if ids and len(list(db.scalars(sa.select(ref.c.id).where(ref.c.id.in_(ids))))) != len(ids):
            raise HTTPException(422, f"Unknown {ref.name} reference")
    try:
        if creating:
            db.execute(t.works.insert().values(id=work_id, **fields))
            db.execute(t.work_identifiers.insert().values(
                work_id=work_id, namespace=data.namespace, value=data.identifier
            ))
        else:
            db.execute(t.works.update().where(t.works.c.id == work_id).values(
                **fields, updated_at=sa.func.now()
            ))
            db.execute(t.work_identifiers.update().where(
                t.work_identifiers.c.work_id == work_id
            ).values(namespace=data.namespace, value=data.identifier))
        for ids, table in ((data.people_ids, t.work_people), (data.tag_ids, t.work_tags)):
            if not creating:
                db.execute(table.delete().where(table.c.work_id == work_id))
            if ids:
                db.execute(table.insert(), [
                    {"work_id": work_id, "entity_id": entity_id} for entity_id in ids
                ])
        work = get_work(db, work_id)
        if track_manual:
            mark_manual(db, work, current)
        record_history(db, work, "create" if creating else "update", history_context)
        return work
    except IntegrityError as exc:
        db.rollback()
        raise conflict() from exc


def set_archived(db, work_id, archived):
    work = get_work(db, work_id, lock=True)
    if work.archived != archived:
        db.execute(t.works.update().where(t.works.c.id == work_id).values(
            archived=archived, updated_at=sa.func.now()
        ))
        work = get_work(db, work_id)
        record_history(db, work, "archive" if archived else "restore")
    save_transaction(db)
    return work


def import_batch(db, rows, *, commit=True):
    created = skipped = 0
    for row in rows:
        if find_identifier(db, row) is not None:
            skipped += 1
        else:
            put_work(db, row)
            created += 1
    if commit:
        save_transaction(db)
    return {"created": created, "skipped": skipped}

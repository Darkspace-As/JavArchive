"""Personal workspace data never participates in metadata merges or provider writes."""
from uuid import uuid4

import sqlalchemy as sa
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.catalog import tables as t
from app.catalog.schemas import normalize
from app.personal.schemas import RecordInput

records = t.personal_records
collections = t.personal_collections
items = t.personal_collection_items
follows = {"people": t.personal_follow_people, "studios": t.personal_follow_studios,
           "series": t.personal_follow_series}


def require_row(db, table, id_, *, lock=False):
    stmt = sa.select(table).where(table.c.id == id_)
    if lock:
        stmt = stmt.with_for_update()
    row = db.execute(stmt).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Record not found")
    return row


def event(db, action, kind, id_):
    db.execute(t.personal_events.insert().values(
        id=uuid4(), action=action, target_type=kind, target_id=id_))


def commit(db):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Duplicate name or concurrent personal change") from exc


def get_record(db, work_id):
    require_row(db, t.works, work_id)
    row = db.execute(sa.select(records).where(records.c.work_id == work_id)).mappings().one_or_none()
    if row:
        return dict(row)
    return dict(work_id=work_id, updated_at=None, **RecordInput().model_dump())


def save_record(db, work_id, body):
    require_row(db, t.works, work_id, lock=True)
    current = get_record(db, work_id)
    if current["revision"] != body.revision:
        raise HTTPException(409, "Personal record changed; reload before saving")
    values = body.model_dump(exclude={"revision"})
    if all(current[k] == v for k, v in values.items()):
        return current
    values.update(revision=uuid4(), updated_at=sa.func.now())
    if current["revision"] is None:
        db.execute(records.insert().values(work_id=work_id, **values))
    else:
        db.execute(records.update().where(records.c.work_id == work_id).values(**values))
    event(db, "record_updated", "work", work_id)
    commit(db)
    return get_record(db, work_id)


def work_rows(db, stmt, limit, offset):
    return [dict(row) for row in db.execute(stmt.order_by(t.works.c.id)
                                           .limit(limit).offset(offset)).mappings()]


def work_query():
    w, i = t.works, t.work_identifiers
    return sa.select(w.c.id.label("work_id"), w.c.title, w.c.archived,
                     i.c.namespace, i.c.value.label("identifier")).select_from(
                         w.join(i, i.c.work_id == w.c.id))


def list_records(db, favorite, status, limit, offset):
    stmt = work_query().join(records, records.c.work_id == t.works.c.id).add_columns(
        records.c.favorite, records.c.rating, records.c.watch_status,
        records.c.note, records.c.personal_tags, records.c.updated_at)
    if favorite:
        stmt = stmt.where(records.c.favorite.is_(True))
    if status:
        stmt = stmt.where(records.c.watch_status == status)
    return work_rows(db, stmt, limit, offset)


def collection_query():
    count = sa.select(sa.func.count()).select_from(items).where(
        items.c.collection_id == collections.c.id).correlate(collections).scalar_subquery()
    return sa.select(collections.c.id, collections.c.name, collections.c.description,
                     collections.c.created_at, count.label("count"))


def get_collection(db, collection_id):
    row = db.execute(collection_query().where(collections.c.id == collection_id)).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Collection not found")
    return dict(row)


def save_collection(db, body, collection_id=None):
    creating = collection_id is None
    if creating:
        collection_id = uuid4()
    else:
        require_row(db, collections, collection_id, lock=True)
    values = dict(name=body.name, name_key=normalize(body.name), description=body.description)
    try:
        if creating:
            db.execute(collections.insert().values(id=collection_id, **values))
        else:
            db.execute(collections.update().where(collections.c.id == collection_id).values(**values))
        event(db, "collection_created" if creating else "collection_updated", "collection", collection_id)
        commit(db)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Collection name already exists") from exc
    return get_collection(db, collection_id)


def delete_collection(db, collection_id):
    require_row(db, collections, collection_id, lock=True)
    # Explicit membership cleanup also keeps SQLite tests independent of cascade settings.
    db.execute(items.delete().where(items.c.collection_id == collection_id))
    db.execute(collections.delete().where(collections.c.id == collection_id))
    event(db, "collection_deleted", "collection", collection_id)
    commit(db)


def membership(db, collection_id, work_id, enabled):
    require_row(db, collections, collection_id, lock=True)
    require_row(db, t.works, work_id)
    condition = sa.and_(items.c.collection_id == collection_id, items.c.work_id == work_id)
    exists = db.scalar(sa.select(items.c.work_id).where(condition)) is not None
    if enabled != exists:
        if enabled:
            db.execute(items.insert().values(collection_id=collection_id, work_id=work_id))
        else:
            db.execute(items.delete().where(condition))
        event(db, "collection_add" if enabled else "collection_remove", "work", work_id)
    commit(db)
    return {"enabled": enabled}


def follow(db, kind, entity_id, enabled):
    require_row(db, t.REFERENCE_TABLES[kind], entity_id, lock=True)
    table = follows[kind]
    condition = table.c.entity_id == entity_id
    exists = db.scalar(sa.select(table.c.entity_id).where(condition)) is not None
    if enabled != exists:
        if enabled:
            db.execute(table.insert().values(entity_id=entity_id))
        else:
            db.execute(table.delete().where(condition))
        event(db, "follow" if enabled else "unfollow", kind, entity_id)
    commit(db)
    return {"enabled": enabled}


def follow_query(kind):
    table, ref = follows[kind], t.REFERENCE_TABLES[kind]
    return sa.select(table.c.entity_id, ref.c.name, table.c.created_at).select_from(
        table.join(ref, table.c.entity_id == ref.c.id)).order_by(ref.c.name_key, ref.c.id)


def summary(db):
    def count(table, *conditions):
        return db.scalar(sa.select(sa.func.count()).select_from(table).where(*conditions))
    return {
        "records": count(records), "favorites": count(records, records.c.favorite.is_(True)),
        "viewings": count(t.personal_viewings),
        "rated": count(records, records.c.rating.is_not(None)),
        "average_rating": db.scalar(sa.select(sa.func.avg(records.c.rating))),
        "notes": count(records, records.c.note.is_not(None), sa.func.trim(records.c.note) != ""),
        "collections": count(collections),
        "following": {kind: count(table) for kind, table in follows.items()},
        "watch_status": {status: count(records, records.c.watch_status == status) for status in
                         ("untracked", "planned", "watching", "watched", "dropped")},
    }

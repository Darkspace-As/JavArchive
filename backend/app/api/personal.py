"""Private single-admin workspace. All endpoints inherit administrator auth."""
import json
from uuid import UUID

import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.encoders import jsonable_encoder

from app.catalog import tables as t
from app.personal import service as s
from app.personal import viewings as journal
from app.personal.schemas import ViewingInput, ViewingOutput, ViewingPage
from app.personal.schemas import CollectionInput, CollectionOutput, FollowKind, RecordInput, RecordOutput, Toggle, WatchStatus
from app.security.auth import DB

router = APIRouter(prefix="/personal")


@router.get("/works/{work_id}", response_model=RecordOutput)
def record(work_id: UUID, db: DB):
    return s.get_record(db, work_id)


@router.put("/works/{work_id}", response_model=RecordOutput)
def update_record(work_id: UUID, body: RecordInput, db: DB):
    return s.save_record(db, work_id, body)


@router.get("/works/{work_id}/viewings", response_model=ViewingPage)
def viewings(work_id: UUID, db: DB, limit: int = Query(30, ge=1, le=100),
             offset: int = Query(0, ge=0)):
    return journal.list_viewings(db, work_id, limit, offset)


@router.put("/works/{work_id}/viewings/{viewing_id}", response_model=ViewingOutput)
def put_viewing(work_id: UUID, viewing_id: UUID, body: ViewingInput, db: DB):
    return journal.put_viewing(db, work_id, viewing_id, body)


@router.delete("/works/{work_id}/viewings/{viewing_id}", status_code=204)
def delete_viewing(work_id: UUID, viewing_id: UUID, db: DB):
    journal.delete_viewing(db, work_id, viewing_id)
    return Response(status_code=204)


@router.get("/records")
def records(db: DB, favorite: bool = False, status: WatchStatus | None = None,
            limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0)):
    return s.list_records(db, favorite, status, limit, offset)


@router.get("/collections", response_model=list[CollectionOutput])
def collections(db: DB, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)):
    return db.execute(s.collection_query().order_by(s.collections.c.name_key, s.collections.c.id)
                      .limit(limit).offset(offset)).mappings().all()


@router.post("/collections", response_model=CollectionOutput, status_code=201)
def create_collection(body: CollectionInput, db: DB):
    return s.save_collection(db, body)


@router.put("/collections/{collection_id}", response_model=CollectionOutput)
def update_collection(collection_id: UUID, body: CollectionInput, db: DB):
    return s.save_collection(db, body, collection_id)


@router.delete("/collections/{collection_id}", status_code=204)
def delete_collection(collection_id: UUID, db: DB):
    s.delete_collection(db, collection_id)
    return Response(status_code=204)


@router.get("/collections/{collection_id}/items")
def members(collection_id: UUID, db: DB, limit: int = Query(30, ge=1, le=100),
            offset: int = Query(0, ge=0)):
    s.get_collection(db, collection_id)
    stmt = s.work_query().join(s.items, s.items.c.work_id == t.works.c.id).where(
        s.items.c.collection_id == collection_id)
    return s.work_rows(db, stmt, limit, offset)


@router.get("/works/{work_id}/collections")
def memberships(work_id: UUID, db: DB, limit: int = Query(100, ge=1, le=100),
                offset: int = Query(0, ge=0)):
    s.require_row(db, t.works, work_id)
    enabled = sa.exists(sa.select(s.items.c.work_id).where(
        s.items.c.collection_id == s.collections.c.id, s.items.c.work_id == work_id))
    return [dict(row) for row in db.execute(s.collection_query().add_columns(enabled.label("enabled"))
                      .order_by(s.collections.c.name_key, s.collections.c.id)
                      .limit(limit).offset(offset)).mappings()]


@router.put("/collections/{collection_id}/items/{work_id}")
def membership(collection_id: UUID, work_id: UUID, body: Toggle, db: DB):
    return s.membership(db, collection_id, work_id, body.enabled)


@router.get("/following/{kind}")
def following(kind: FollowKind, db: DB, limit: int = Query(30, ge=1, le=100),
              offset: int = Query(0, ge=0)):
    return [dict(row) for row in db.execute(s.follow_query(kind).limit(limit).offset(offset)).mappings()]


@router.get("/following/{kind}/{entity_id}")
def follow_status(kind: FollowKind, entity_id: UUID, db: DB):
    s.require_row(db, t.REFERENCE_TABLES[kind], entity_id)
    table = s.follows[kind]
    return {"enabled": db.scalar(sa.select(table.c.entity_id).where(
        table.c.entity_id == entity_id)) is not None}


@router.put("/following/{kind}/{entity_id}")
def follow(kind: FollowKind, entity_id: UUID, body: Toggle, db: DB):
    return s.follow(db, kind, entity_id, body.enabled)


@router.get("/summary")
def summary(db: DB):
    return s.summary(db)


@router.get("/events")
def events(db: DB, limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0)):
    return [dict(row) for row in db.execute(sa.select(t.personal_events).order_by(t.personal_events.c.created_at.desc(),
                      t.personal_events.c.id).limit(limit).offset(offset)).mappings()]


@router.get("/export")
def export(db: DB):
    # Bounded explicit snapshot; never silently truncate.
    budget = 20_000_000

    def rows(stmt):
        nonlocal budget
        result = []
        for row in db.execute(stmt.limit(10001).execution_options(yield_per=100)).mappings():
            if len(result) >= 10000:
                raise HTTPException(413, "Personal export exceeds 10000 rows per section; use database backup")
            encoded = jsonable_encoder(dict(row))
            budget -= len(json.dumps(encoded, ensure_ascii=False, separators=(",", ":")).encode()) + 1
            if budget < 0:
                raise HTTPException(413, "Personal export exceeds 20 MB; use database backup")
            result.append(encoded)
        return result

    payload = {"schema_version": 1, "records": rows(s.work_query().join(
        s.records, s.records.c.work_id == t.works.c.id).add_columns(
            s.records.c.favorite, s.records.c.rating, s.records.c.watch_status,
            s.records.c.note, s.records.c.personal_tags, s.records.c.updated_at)),
        "collections": rows(s.collection_query()),
        "memberships": rows(s.work_query().join(s.items, s.items.c.work_id == t.works.c.id)
                            .add_columns(s.items.c.collection_id)),
        "following": {kind: rows(s.follow_query(kind)) for kind in s.follows},
        "events": rows(sa.select(t.personal_events)),
        "viewings": rows(sa.select(t.personal_viewings).order_by(
            t.personal_viewings.c.work_id, t.personal_viewings.c.viewed_on,
            t.personal_viewings.c.id))}
    content = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    if len(content) > 20_000_000:
        raise HTTPException(413, "Personal export exceeds 20 MB; use database backup")
    return Response(content, media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="javarchive-personal.json"'})

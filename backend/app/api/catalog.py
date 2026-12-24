from typing import Annotated, Literal
from uuid import UUID, uuid4

import sqlalchemy as sa
from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalog import service as s, tables as t
from app.catalog.search import hydrate
from app.catalog.exchange import export_csv, parse_csv
from app.catalog.schemas import (
    Batch, HistoryOutput, ImportResult, RefInput, RefOutput, WorkInput, WorkOutput, normalize,
)
from app.database.session import session

router = APIRouter()
Kind = Literal["people", "studios", "publishers", "series", "tags", "sources"]


DB = Annotated[Session, Depends(session)]


def ref_row(db, table, entity_id):
    row = db.execute(sa.select(table).where(table.c.id == entity_id)).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Reference not found")
    return {key: row[key] for key in ("id", "name", "created_at")}


@router.get("/references/{kind}", response_model=list[RefOutput])
def list_references(kind: Kind, db: DB, limit: int = Query(100, ge=1, le=500),
                    offset: int = Query(0, ge=0), q: str = Query('', max_length=250)):
    table = t.REFERENCE_TABLES[kind]
    stmt = sa.select(table.c.id, table.c.name, table.c.created_at)
    if q.strip():
        key = normalize(q)
        condition = table.c.name_key.contains(key, autoescape=True)
        aliases = {"people": t.people_aliases, "studios": t.studios_aliases}.get(kind)
        if aliases is not None:
            condition = sa.or_(condition, sa.exists(sa.select(aliases.c.entity_id).where(
                aliases.c.entity_id == table.c.id, aliases.c.name_key.contains(key, autoescape=True))))
        stmt = stmt.where(condition)
    return db.execute(stmt.order_by(
        table.c.name_key, table.c.id
    ).limit(limit).offset(offset)).mappings().all()


@router.post("/references/{kind}", response_model=RefOutput, status_code=201)
def create_reference(kind: Kind, body: RefInput, db: DB):
    table = t.REFERENCE_TABLES[kind]
    entity_id = uuid4()
    try:
        db.execute(table.insert().values(id=entity_id, name=body.name,
                                        name_key=normalize(body.name)))
        result = ref_row(db, table, entity_id)
        s.save_transaction(db)
        return result
    except IntegrityError as exc:
        db.rollback()
        raise s.conflict() from exc


@router.get("/references/{kind}/{entity_id}", response_model=RefOutput)
def get_reference(kind: Kind, entity_id: UUID, db: DB):
    return ref_row(db, t.REFERENCE_TABLES[kind], entity_id)


@router.put("/references/{kind}/{entity_id}", response_model=RefOutput)
def update_reference(kind: Kind, entity_id: UUID, body: RefInput, db: DB):
    table = t.REFERENCE_TABLES[kind]
    try:
        result = db.execute(table.update().where(table.c.id == entity_id).values(
            name=body.name, name_key=normalize(body.name)
        ))
        if result.rowcount == 0:
            raise HTTPException(404, "Reference not found")
        row = ref_row(db, table, entity_id)
        s.save_transaction(db)
        return row
    except IntegrityError as exc:
        db.rollback()
        raise s.conflict() from exc


@router.delete("/references/{kind}/{entity_id}", status_code=204)
def delete_reference(kind: Kind, entity_id: UUID, db: DB):
    table = t.REFERENCE_TABLES[kind]
    try:
        result = db.execute(table.delete().where(table.c.id == entity_id))
        if result.rowcount == 0:
            raise HTTPException(404, "Reference not found")
        s.save_transaction(db)
    except IntegrityError as exc:
        db.rollback()
        raise s.conflict() from exc
    return Response(status_code=204)


Shelf = Literal["recent", "favorite", "rated", "viewed", "planned"]


def work_page(db, limit, offset, include_archived=False, q='', ref_kind=None, ref_id=None,
              shelf=None):
    stmt = sa.select(t.works.c.id)
    if not include_archived:
        stmt = stmt.where(t.works.c.archived.is_(False))
    if q.strip():
        ident = t.work_identifiers
        stmt = stmt.where(sa.or_(
            t.works.c.title.icontains(q.strip(), autoescape=True),
            sa.exists(sa.select(ident.c.work_id).where(
                ident.c.work_id == t.works.c.id,
                ident.c.value.contains(normalize(q), autoescape=True),
            )),
        ))
    if ref_kind in ("people", "tags") and ref_id:
        link = t.work_people if ref_kind == "people" else t.work_tags
        stmt = stmt.where(sa.exists(sa.select(link.c.work_id).where(
            link.c.work_id == t.works.c.id, link.c.entity_id == ref_id
        )))
    elif ref_kind and ref_id:
        field = {"studios": "studio_id", "publishers": "publisher_id",
                 "series": "series_id", "sources": "source_id"}[ref_kind]
        stmt = stmt.where(t.works.c[field] == ref_id)
    if shelf:
        if shelf == "viewed":
            views = t.personal_viewings.c
            latest = sa.select(sa.func.max(views.viewed_on)).where(
                views.work_id == t.works.c.id).scalar_subquery()
            stmt = stmt.where(latest.is_not(None)).order_by(latest.desc())
        elif shelf != "recent":
            p = t.personal_records.c
            stmt = stmt.join(t.personal_records, p.work_id == t.works.c.id)
            if shelf == "favorite":
                stmt = stmt.where(p.favorite.is_(True))
            elif shelf == "planned":
                stmt = stmt.where(p.watch_status == "planned")
            else:
                stmt = stmt.where(p.rating.is_not(None)).order_by(p.rating.desc())
            stmt = stmt.order_by(p.updated_at.desc())
        stmt = stmt.order_by(t.works.c.updated_at.desc())
    ids = list(db.scalars(stmt.order_by(t.works.c.id).limit(limit).offset(offset)))
    return hydrate(db, ids)


@router.get("/works", response_model=list[WorkOutput])
def list_works(db: DB, limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0),
               include_archived: bool = False, q: str = Query('', max_length=250),
               ref_kind: Kind | None = None, ref_id: UUID | None = None,
               shelf: Shelf | None = None):
    if bool(ref_kind) != bool(ref_id):
        raise HTTPException(422, 'Specify both ref_kind and ref_id')
    return work_page(db, limit, offset, include_archived, q, ref_kind, ref_id, shelf)


@router.post("/works", response_model=WorkOutput, status_code=201)
def create_work(body: WorkInput, db: DB):
    work = s.put_work(db, body)
    s.save_transaction(db)
    return work


@router.get("/works/{work_id}", response_model=WorkOutput)
def get_work(work_id: UUID, db: DB):
    return s.get_work(db, work_id)


@router.put("/works/{work_id}", response_model=WorkOutput)
def update_work(work_id: UUID, body: WorkInput, db: DB):
    work = s.put_work(db, body, work_id)
    s.save_transaction(db)
    return work


@router.delete("/works/{work_id}", response_model=WorkOutput)
def archive_work(work_id: UUID, db: DB):
    return s.set_archived(db, work_id, True)


@router.post("/works/{work_id}/restore", response_model=WorkOutput)
def restore_work(work_id: UUID, db: DB):
    return s.set_archived(db, work_id, False)


@router.get("/works/{work_id}/history", response_model=list[HistoryOutput])
def history(work_id: UUID, db: DB, limit: int = Query(100, ge=1, le=500),
            offset: int = Query(0, ge=0)):
    s.get_work(db, work_id)
    table = t.metadata_history
    return db.execute(sa.select(table.c.id, table.c.action, table.c.snapshot,
                                table.c.created_at).where(
        table.c.work_id == work_id
    ).order_by(table.c.created_at.desc(), table.c.id).limit(limit).offset(offset)).mappings().all()


@router.post("/import/json", response_model=ImportResult)
def import_json(batch: Batch, db: DB):
    return s.import_batch(db, batch.works)


@router.post("/import/csv", response_model=ImportResult)
def import_csv(db: DB, raw: Annotated[str, Body(media_type="text/csv", max_length=2_000_000)]):
    return s.import_batch(db, parse_csv(raw).works)


@router.get("/export/json", response_model=Batch)
def json_export(db: DB, limit: int = Query(500, ge=1, le=500), offset: int = Query(0, ge=0)):
    return {"works": [work.model_dump(include=set(WorkInput.model_fields))
                      for work in work_page(db, limit, offset)]}


@router.get("/export/csv")
def csv_export(db: DB, limit: int = Query(500, ge=1, le=500), offset: int = Query(0, ge=0)):
    return Response(export_csv(work_page(db, limit, offset)), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="works.csv"'})


@router.get("/stats")
def stats(db: DB) -> dict[str, int]:
    result = {
        "works": db.scalar(sa.select(sa.func.count()).select_from(t.works).where(
            t.works.c.archived.is_(False)
        )),
        "archived": db.scalar(sa.select(sa.func.count()).select_from(t.works).where(
            t.works.c.archived.is_(True)
        )),
    }
    for kind, table in t.REFERENCE_TABLES.items():
        result[kind] = db.scalar(sa.select(sa.func.count()).select_from(table))
    return result

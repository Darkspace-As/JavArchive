from uuid import UUID

import sqlalchemy as sa
from fastapi import APIRouter, Query

from app.catalog.tables import source_profiles
from app.security.auth import DB
from app.sources import service
from app.sources.schemas import PreviewInput, PreviewResult, SourceInput, SourceOutput

router = APIRouter(prefix="/source-profiles")


@router.get("/providers")
def providers():
    return service.available()


@router.get("", response_model=list[SourceOutput])
def list_profiles(db: DB, limit: int = Query(50, ge=1, le=100),
                  offset: int = Query(0, ge=0)):
    return db.execute(sa.select(source_profiles).order_by(
        source_profiles.c.created_at.desc(), source_profiles.c.id
    ).limit(limit).offset(offset)).mappings().all()


@router.post("", response_model=SourceOutput, status_code=201)
def create(body: SourceInput, db: DB):
    return service.save(db, body)


@router.get("/{source_id}", response_model=SourceOutput)
def detail(source_id: UUID, db: DB):
    return service.get(db, source_id)


@router.put("/{source_id}", response_model=SourceOutput)
def update(source_id: UUID, body: SourceInput, db: DB):
    return service.save(db, body, source_id)


@router.post("/{source_id}/preview", response_model=PreviewResult)
def preview(source_id: UUID, body: PreviewInput, db: DB):
    return service.preview(db, source_id, body)

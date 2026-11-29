"""Administrator-owned aliases and one private, sanitized cover per work."""
import base64
import binascii
import hashlib
from io import BytesIO
from typing import Literal
from uuid import UUID

import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, Query, Response
from javarchive_sdk import StrictModel
from PIL import Image, UnidentifiedImageError
from pydantic import Field

from app.catalog import tables as t
from app.catalog.schemas import normalize
from app.security.auth import DB

router = APIRouter(prefix="/enrichment")
Kind = Literal["works", "people", "studios"]
ALIAS = {"works": t.works_aliases, "people": t.people_aliases, "studios": t.studios_aliases}
MAX_INPUT = 1_000_000
MAX_PIXELS = 4_000_000


class Alias(StrictModel):
    language: Literal["und", "zh-CN", "en", "ja"]
    name: str = Field(min_length=1, max_length=500)


class Aliases(StrictModel):
    aliases: list[Alias] = Field(max_length=30)


def target(db, kind, entity_id, lock=False):
    table = t.works if kind == "works" else t.REFERENCE_TABLES[kind]
    query = sa.select(table.c.id).where(table.c.id == entity_id)
    if lock:
        query = query.with_for_update()
    if db.scalar(query) is None:
        raise HTTPException(404, "Catalog entity not found")


@router.get("/aliases/{kind}/{entity_id}", response_model=Aliases)
def aliases(kind: Kind, entity_id: UUID, db: DB):
    target(db, kind, entity_id)
    a = ALIAS[kind]
    return {"aliases": [dict(r) for r in db.execute(
        sa.select(a.c.language, a.c.name).where(a.c.entity_id == entity_id)
        .order_by(a.c.language, a.c.name_key)).mappings()]}


@router.put("/aliases/{kind}/{entity_id}", response_model=Aliases)
def save_aliases(kind: Kind, entity_id: UUID, body: Aliases, db: DB):
    target(db, kind, entity_id, True)
    a = ALIAS[kind]
    rows = []
    seen = set()
    for alias in body.aliases:
        key = normalize(alias.name)
        if not 1 <= len(key) <= 500 or (alias.language, key) in seen:
            raise HTTPException(422, "Invalid or duplicate alias")
        seen.add((alias.language, key))
        rows.append(dict(entity_id=entity_id, language=alias.language,
                         name_key=key, name=alias.name.strip()))
    db.execute(a.delete().where(a.c.entity_id == entity_id))
    if rows:
        db.execute(a.insert(), rows)
    db.commit()
    return aliases(kind, entity_id, db)


class CoverInput(StrictModel):
    data: str = Field(min_length=1, max_length=1_333_336)
    authorization_note: str = Field(min_length=1, max_length=500)


def sanitize(data):
    try:
        raw = base64.b64decode(data, validate=True)
        if not 1 <= len(raw) <= MAX_INPUT:
            raise ValueError("Size")
        with Image.open(BytesIO(raw), formats=["PNG", "JPEG"]) as source:
            if (source.width * source.height > MAX_PIXELS or
                    getattr(source, "n_frames", 1) != 1):
                raise ValueError("Dimensions or frames")
            source.load()
            image = source.convert("RGB")
            image.thumbnail((800, 1200))
            clean = Image.new("RGB", image.size)
            clean.paste(image)
            out = BytesIO()
            clean.save(out, format="JPEG", quality=82, optimize=True)
            result = out.getvalue()
            if len(result) > MAX_INPUT:
                raise ValueError("Output size")
            return result, clean.width, clean.height
    except (ValueError, OSError, binascii.Error, UnidentifiedImageError,
            Image.DecompressionBombError) as exc:
        raise HTTPException(422, "Invalid JPEG/PNG cover or size limit exceeded") from exc


@router.put("/covers/{work_id}", status_code=204)
def upload_cover(work_id: UUID, body: CoverInput, db: DB):
    if not body.authorization_note.strip():
        raise HTTPException(422, "Authorization note required")
    content, width, height = sanitize(body.data)
    target(db, "works", work_id, True)
    c = t.work_covers
    values = dict(content=content, width=width, height=height,
                  sha256=hashlib.sha256(content).hexdigest(),
                  authorization_note=body.authorization_note.strip(), updated_at=sa.func.now())
    if not db.execute(c.update().where(c.c.work_id == work_id).values(**values)).rowcount:
        db.execute(c.insert().values(work_id=work_id, **values))
    db.commit()
    return Response(status_code=204)


@router.get("/covers/{work_id}")
def cover(work_id: UUID, db: DB):
    data = db.scalar(sa.select(t.work_covers.c.content).where(t.work_covers.c.work_id == work_id))
    if data is None:
        raise HTTPException(404, "Cover not found")
    return Response(data, media_type="image/jpeg", headers={
        "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


@router.get("/cover-info/{work_id}")
def cover_info(work_id: UUID, db: DB):
    target(db, "works", work_id)
    c = t.work_covers.c
    row = db.execute(sa.select(c.sha256, c.width, c.height, c.authorization_note, c.updated_at)
                     .where(c.work_id == work_id)).mappings().one_or_none()
    return dict(row) if row else None


@router.get("/cover-index")
def cover_index(db: DB, ids: str = Query(default="", max_length=3700)):
    try:
        values = [UUID(value) for value in ids.split(",") if value]
    except ValueError as exc:
        raise HTTPException(422, "Invalid work ID") from exc
    if len(values) > 100:
        raise HTTPException(422, "Too many work IDs")
    return list(db.scalars(sa.select(t.work_covers.c.work_id)
                           .where(t.work_covers.c.work_id.in_(values))))


@router.delete("/covers/{work_id}", status_code=204)
def delete_cover(work_id: UUID, db: DB):
    target(db, "works", work_id, True)
    db.execute(t.work_covers.delete().where(t.work_covers.c.work_id == work_id))
    db.commit()
    return Response(status_code=204)

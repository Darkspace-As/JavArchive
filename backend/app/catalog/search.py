"""Database-owned filters and bounded batch hydration.

PostgreSQL simple full-text search is optional; substring mode also works on SQLite.
No search service or network access is required.
"""
from datetime import date
from typing import Literal
from uuid import UUID

import sqlalchemy as sa
from javarchive_sdk import StrictModel
from pydantic import Field, model_validator

from app.catalog import tables as t
from app.catalog.schemas import WorkOutput, normalize

Sort = Literal["id", "release_desc", "release_asc", "title", "updated_desc", "created_desc", "relevance"]
Kind = Literal["people", "tags", "studios", "publishers", "series", "sources"]
# Static expression shared with the PostgreSQL migration, never user-interpolated.
VECTOR = sa.literal_column(
    "to_tsvector('simple'::regconfig, coalesce(works.title, '') || ' ' || "
    "coalesce(works.description, ''))"
)


class Filters(StrictModel):
    q: str = Field(default="", max_length=250)
    mode: Literal["substring", "fulltext", "fuzzy"] = "substring"
    namespace: str = Field(default="", max_length=80)
    identifier: str = Field(default="", max_length=160)
    people_id: UUID | None = None
    tag_id: UUID | None = None
    studio_id: UUID | None = None
    publisher_id: UUID | None = None
    series_id: UUID | None = None
    source_id: UUID | None = None
    date_from: date | None = None
    date_to: date | None = None
    duration_min: int | None = Field(default=None, ge=1, le=100000)
    duration_max: int | None = Field(default=None, ge=1, le=100000)
    include_archived: bool = False
    missing: Literal["release_date", "duration_minutes", "description", "source_reference"] | None = None
    sort: Sort = "release_desc"
    ref_kind: Kind | None = None
    ref_id: UUID | None = None

    @model_validator(mode="after")
    def ranges(self):
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("Invalid date range")
        if self.duration_min is not None and self.duration_max is not None and self.duration_min > self.duration_max:
            raise ValueError("Invalid duration range")
        if bool(self.ref_kind) != bool(self.ref_id):
            raise ValueError("Reference kind and ID must be paired")
        return self


def linked(table, entity_id):
    return sa.exists(sa.select(table.c.work_id).where(
        table.c.work_id == t.works.c.id, table.c.entity_id == entity_id))


def filtered(db, filters):
    w, i = t.works, t.work_identifiers
    stmt = sa.select(w.c.id).select_from(w.join(i, i.c.work_id == w.c.id))
    if not filters.include_archived:
        stmt = stmt.where(w.c.archived.is_(False))
    if filters.namespace.strip():
        stmt = stmt.where(i.c.namespace == normalize(filters.namespace))
    if filters.identifier.strip():
        stmt = stmt.where(i.c.value == normalize(filters.identifier))
    if filters.q.strip():
        q = filters.q.strip()
        key = normalize(q)
        exact = i.c.value == key
        if filters.mode == "fulltext" and db.get_bind().dialect.name == "postgresql":
            match = VECTOR.op("@@")(sa.func.plainto_tsquery(sa.literal_column("'simple'::regconfig"), q))
        else:
            tokens = q.split() if filters.mode == "fulltext" else [q]
            match = sa.and_(*(sa.or_(w.c.title.icontains(token, autoescape=True),
                w.c.description.icontains(token, autoescape=True)) for token in tokens))
        if filters.mode == "fuzzy" and db.get_bind().dialect.name == "postgresql" and len(q) >= 3:
            match = sa.or_(match, sa.func.lower(w.c.title).bool_op("%")(q.lower()))
        alias = t.works_aliases
        alias_match = alias.c.name_key.contains(key, autoescape=True)
        if filters.mode == "fuzzy" and db.get_bind().dialect.name == "postgresql" and len(key) >= 3:
            alias_match = sa.or_(alias_match, alias.c.name_key.bool_op("%")(key))
        # Independent candidate queries enable index use and avoid per-row
        # correlated matching. IN deduplicates overlapping match paths.
        candidates = [
            sa.select(i.c.work_id).where(sa.or_(exact, i.c.value.contains(key, autoescape=True))),
            sa.select(w.c.id).where(match),
            sa.select(alias.c.entity_id).where(alias_match),
            sa.select(w.c.id).select_from(w.join(t.studios_aliases,
                w.c.studio_id == t.studios_aliases.c.entity_id)).where(
                    t.studios_aliases.c.name_key.contains(key, autoescape=True)),
            sa.select(t.work_people.c.work_id).select_from(t.work_people.join(
                t.people_aliases, t.work_people.c.entity_id == t.people_aliases.c.entity_id)).where(
                    t.people_aliases.c.name_key.contains(key, autoescape=True)),
        ]
        for links, refs in ((t.work_people, t.people), (t.work_tags, t.tags)):
            candidates.append(sa.select(links.c.work_id).select_from(
                links.join(refs, links.c.entity_id == refs.c.id)).where(
                    refs.c.name_key.contains(key, autoescape=True)))
        matches = sa.union_all(*candidates).subquery()
        stmt = stmt.where(w.c.id.in_(sa.select(matches.c[0])))
    for field, value in (("studio_id", filters.studio_id), ("publisher_id", filters.publisher_id),
                         ("series_id", filters.series_id), ("source_id", filters.source_id)):
        if value:
            stmt = stmt.where(w.c[field] == value)
    for table, value in ((t.work_people, filters.people_id), (t.work_tags, filters.tag_id)):
        if value:
            stmt = stmt.where(linked(table, value))
    if filters.ref_kind and filters.ref_id:
        kind = filters.ref_kind
        if kind in ("people", "tags"):
            stmt = stmt.where(linked(t.work_people if kind == "people" else t.work_tags, filters.ref_id))
        else:
            field = {"studios": "studio_id", "publishers": "publisher_id",
                     "series": "series_id", "sources": "source_id"}[kind]
            stmt = stmt.where(w.c[field] == filters.ref_id)
    for column, low, high in ((w.c.release_date, filters.date_from, filters.date_to),
                              (w.c.duration_minutes, filters.duration_min, filters.duration_max)):
        if low is not None:
            stmt = stmt.where(column >= low)
        if high is not None:
            stmt = stmt.where(column <= high)
    if filters.missing:
        column = w.c[filters.missing]
        condition = column.is_(None)
        if filters.missing in ("description", "source_reference"):
            condition = sa.or_(condition, sa.func.trim(column) == "")
        stmt = stmt.where(condition)
    return stmt


def ordering(sort, q=""):
    if sort == "relevance":
        key = normalize(q)
        alias = t.works_aliases
        rank = sa.case((t.work_identifiers.c.value == key, 0),
                       (sa.func.lower(t.works.c.title) == q.strip().lower(), 1),
                       (t.works.c.id.in_(sa.select(alias.c.entity_id).where(alias.c.name_key == key)), 2),
                       (t.work_identifiers.c.value.startswith(key, autoescape=True), 3),
                       else_=4)
        return (rank, t.works.c.id) if key else (t.works.c.id,)
    w = t.works.c
    values = {
        "id": w.id, "release_desc": w.release_date.desc().nulls_last(),
        "release_asc": w.release_date.asc().nulls_last(),
        "title": sa.func.lower(w.title), "updated_desc": w.updated_at.desc(),
        "created_desc": w.created_at.desc(),
    }
    return (values[sort], w.id)


def hydrate(db, ids):
    """Three bounded queries regardless of page length; preserve ID ordering."""
    if not ids:
        return []
    i, w = t.work_identifiers, t.works
    rows = {row["id"]: dict(row) for row in db.execute(sa.select(
        w, i.c.namespace, i.c.value.label("identifier")
    ).select_from(w.join(i, i.c.work_id == w.c.id)).where(w.c.id.in_(ids))).mappings()}
    for row in rows.values():
        row.update(people_ids=[], tag_ids=[])
    for name, table in (("people_ids", t.work_people), ("tag_ids", t.work_tags)):
        for work_id, entity_id in db.execute(sa.select(table.c.work_id, table.c.entity_id).where(
                table.c.work_id.in_(ids)).order_by(table.c.entity_id)):
            if work_id in rows:
                rows[work_id][name].append(entity_id)
    return [WorkOutput.model_validate(rows[id_]) for id_ in ids if id_ in rows]


def page(db, filters, limit=50, offset=0):
    stmt = filtered(db, filters)
    ids = list(db.scalars(stmt.order_by(*ordering(filters.sort, filters.q)).limit(limit).offset(offset)))
    return hydrate(db, ids)


def count(db, filters):
    return db.scalar(sa.select(sa.func.count()).select_from(filtered(db, filters).subquery()))


def calendar(db, start, end):
    if end < start or (end-start).days > 365:
        raise ValueError("Calendar range must be within 366 days")
    w = t.works
    return db.execute(sa.select(w.c.release_date.label("date"), sa.func.count().label("count"))
        .where(w.c.archived.is_(False), w.c.release_date.between(start, end))
        .group_by(w.c.release_date).order_by(w.c.release_date)).mappings().all()

from datetime import date

from fastapi import APIRouter, HTTPException, Query
from pydantic import Field

from app.catalog import search
from app.catalog.schemas import WorkOutput
from app.security.auth import DB
from javarchive_sdk import StrictModel

router = APIRouter(prefix="/search")


class SearchRequest(StrictModel):
    filters: search.Filters = Field(default_factory=search.Filters)
    limit: int = Field(default=24, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=1000000)


class SearchResult(StrictModel):
    total: int
    works: list[WorkOutput]


@router.post("/works", response_model=SearchResult)
def works(body: SearchRequest, db: DB):
    return {"total": search.count(db, body.filters),
            "works": search.page(db, body.filters, body.limit, body.offset)}


class CalendarDay(StrictModel):
    date: date
    count: int


@router.get("/calendar", response_model=list[CalendarDay])
def calendar(start: date, end: date, db: DB):
    try:
        return search.calendar(db, start, end)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/suggestions")
def suggestions(db: DB, q: str = Query(min_length=2, max_length=250)):
    if len(q.strip()) < 2:
        return []
    return [{"id": w.id, "title": w.title, "identifier": w.identifier}
            for w in search.page(db, search.Filters(q=q, sort="relevance"), 8)]

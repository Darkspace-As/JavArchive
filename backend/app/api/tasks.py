from uuid import UUID

import sqlalchemy as sa
from fastapi import APIRouter, Query

from app.catalog.tables import collection_tasks, task_events
from app.security.auth import DB
from app.tasks import service
from app.tasks.schemas import TaskInput, TaskOutput, TaskStatus, TaskEvent

router = APIRouter(prefix="/tasks")


@router.get("", response_model=list[TaskOutput])
def list_tasks(db: DB, status: TaskStatus | None = None,
               source_id: UUID | None = None, limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0)):
    stmt = service.listing()
    if status:
        stmt = stmt.where(collection_tasks.c.status == status)
    if source_id:
        stmt = stmt.where(collection_tasks.c.source_id == source_id)
    return db.execute(stmt.order_by(collection_tasks.c.created_at.desc(),
        collection_tasks.c.id).limit(limit).offset(offset)).mappings().all()


@router.post("", response_model=TaskOutput, status_code=202)
def create(body: TaskInput, db: DB):
    return service.enqueue(db, body.source_id, body.identifier)


@router.get("/{task_id}", response_model=TaskOutput)
def detail(task_id: UUID, db: DB):
    return service.detail(db, task_id)


@router.post("/{task_id}/cancel", response_model=TaskOutput)
def cancel(task_id: UUID, db: DB):
    return service.cancel(db, task_id)


@router.post("/{task_id}/retry", response_model=TaskOutput, status_code=202)
def retry(task_id: UUID, db: DB):
    return service.retry(db, task_id)


@router.get("/{task_id}/events", response_model=list[TaskEvent])
def events(task_id: UUID, db: DB, limit: int = Query(50, ge=1, le=100),
           offset: int = Query(0, ge=0)):
    service.detail(db, task_id)
    return db.execute(sa.select(task_events).where(task_events.c.task_id == task_id)
                      .order_by(task_events.c.created_at.desc(), task_events.c.id)
                      .limit(limit).offset(offset)).mappings().all()

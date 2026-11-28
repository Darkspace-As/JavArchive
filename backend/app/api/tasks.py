from uuid import UUID

from fastapi import APIRouter, Query

from app.catalog.tables import collection_tasks
from app.security.auth import DB
from app.tasks import service
from app.tasks.schemas import TaskInput, TaskOutput, TaskStatus

router = APIRouter(prefix="/tasks")


@router.get("", response_model=list[TaskOutput])
def list_tasks(db: DB, status: TaskStatus | None = None,
               limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0)):
    stmt = service.listing()
    if status:
        stmt = stmt.where(collection_tasks.c.status == status)
    return db.execute(stmt.order_by(collection_tasks.c.created_at.desc(),
        collection_tasks.c.id).limit(limit).offset(offset)).mappings().all()


@router.post("", response_model=TaskOutput, status_code=202)
def create(body: TaskInput, db: DB):
    return service.enqueue(db, body.source_id, body.identifier)


@router.get("/{task_id}", response_model=TaskOutput)
def detail(task_id: UUID, db: DB):
    return service.detail(db, task_id)

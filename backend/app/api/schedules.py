from uuid import UUID

from fastapi import APIRouter

from app.security.auth import DB
from app.schedules import service
from app.schedules.schemas import ScheduleInput, ScheduleOutput
from app.sources import service as sources

router = APIRouter(prefix="/schedules")


@router.get("/{source_id}", response_model=ScheduleOutput)
def get(source_id: UUID, db: DB):
    sources.get(db, source_id)
    return service.get(db, source_id)


@router.put("/{source_id}", response_model=ScheduleOutput)
def configure(source_id: UUID, body: ScheduleInput, db: DB):
    return service.configure(db, source_id, body)

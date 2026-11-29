from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.database.session import check_database

router = APIRouter()


class Health(BaseModel):
    status: str
    database: str
    version: str


@router.get("/health", response_model=Health, responses={503: {"model": Health}})
def health():
    try:
        ready = check_database()
    except (SQLAlchemyError, ValidationError):
        ready = False
    result = Health(
        status="ok" if ready else "unavailable",
        database="connected" if ready else "unavailable",
        version="1.0.0-rc.2",
    )
    return JSONResponse(status_code=200 if ready else 503, content=result.model_dump())

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db


router = APIRouter(prefix="/health", tags=["Salud"])


class ServiceHealth(BaseModel):
    status: Literal["ok"]
    service: str
    version: str


class DatabaseHealth(BaseModel):
    status: Literal["ok"]
    database: str
    user: str


@router.get("")
def health_check() -> ServiceHealth:
    return ServiceHealth(status="ok", service="matches-analytics-api", version=settings.APP_VERSION)


@router.get("/database", responses={503: {"description": "Base de datos no disponible"}})
def database_health_check(db: Annotated[Session, Depends(get_db)]) -> DatabaseHealth:
    try:
        database, user = db.execute(text("SELECT current_database(), current_user")).one()
    except SQLAlchemyError as exc:
        logging.getLogger(__name__).warning("Fallo en la comprobación de PostgreSQL (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Database connection unavailable") from exc
    return DatabaseHealth(status="ok", database=database, user=user)

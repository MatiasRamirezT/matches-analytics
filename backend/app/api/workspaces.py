from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.workspace import Workspace


router = APIRouter(prefix="/workspaces", tags=["Espacios de trabajo"])


class WorkspaceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


@router.get("", response_model=list[WorkspaceRead], responses={503: {"description": "Base de datos no disponible"}})
def list_workspaces(request: Request, db: Annotated[Session, Depends(get_db)]):
    query = select(Workspace).order_by(Workspace.name, Workspace.id)
    if not request.state.owner:
        query = query.where(Workspace.id == settings.PUBLIC_WORKSPACE_ID)
    return db.scalars(query).all()

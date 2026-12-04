from datetime import datetime

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select

from app.api.catalogs import DB, ItemId, WorkspaceId, commit_catalog, require_workspace
from app.models.stat_type import StatType
from app.schemas.matches import MatchInput, MatchRead, StatCreate, StatRead
from app.services.matches import lock_match, read_matches, save_match


router = APIRouter(tags=["Partidos"])


@router.get("/stat-types", response_model=list[StatRead])
def stat_types(db: DB):
    return db.scalars(select(StatType).order_by(StatType.id)).all()


@router.post("/stat-types", response_model=StatRead, status_code=201)
def add_stat_type(body: StatCreate, db: DB):
    metric = StatType(code="custom_" + body.code, name=body.name, unit=body.unit,
                      value_kind=body.value_kind, min_value=0, max_value=100 if body.unit == "percent" else None)
    db.add(metric)
    commit_catalog(db, duplicate_detail="Ya existe una métrica global con ese código.")
    return metric


@router.get("/matches", response_model=list[MatchRead])
def list_matches(db: DB, workspace_id: WorkspaceId):
    require_workspace(db, workspace_id)
    return read_matches(db, workspace_id)


@router.get("/matches/{item_id}", response_model=MatchRead)
def match_detail(item_id: ItemId, db: DB, workspace_id: WorkspaceId):
    rows = read_matches(db, workspace_id, item_id)
    if not rows:
        raise HTTPException(404, "Partido no encontrado en este espacio.")
    return rows[0]


@router.post("/matches", response_model=MatchRead, status_code=201)
def create_match(body: MatchInput, db: DB, workspace_id: WorkspaceId):
    require_workspace(db, workspace_id)
    return save_match(db, workspace_id, body)


@router.put("/matches/{item_id}", response_model=MatchRead)
def replace_match(item_id: ItemId, body: MatchInput, db: DB, workspace_id: WorkspaceId,
                  expected_updated_at: datetime | None = None):
    match = lock_match(db, workspace_id, item_id, expected_updated_at)
    return save_match(db, workspace_id, body, match)


@router.delete("/matches/{item_id}", status_code=204)
def delete_match(item_id: ItemId, db: DB, workspace_id: WorkspaceId, expected_updated_at: datetime | None = None):
    match = lock_match(db, workspace_id, item_id, expected_updated_at)
    db.delete(match)
    db.commit()
    return Response(status_code=204)

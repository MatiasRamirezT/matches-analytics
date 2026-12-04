from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.api.catalogs import DB, ItemId, WorkspaceId, get_item
from app.models.team import Team
from app.services.analytics import HEAD_TO_HEAD, summaries

router = APIRouter(prefix="/analytics", tags=["Estadísticas"])
Side = Literal["ALL", "HOME", "AWAY"]
TeamId = Annotated[int, Query(gt=0, le=2147483647)]
Limit = Annotated[int | None, Query(ge=1, le=2147483647)]


class Metric(BaseModel):
    code: str
    name: str
    unit: str
    average: float | None
    sample_size: int


class Comparison(BaseModel):
    first: list[Metric]
    second: list[Metric]
    coincidences: list[str]


class Encounter(BaseModel):
    match_id: int
    played_on: date
    first_side: Literal["HOME", "AWAY"]
    first_goals: int
    second_goals: int


def check_pair(db, workspace_id, first, second):
    if first == second:
        raise HTTPException(422, "Selecciona dos equipos distintos.")
    for team_id in (first, second):
        get_item(db, Team, workspace_id, team_id)


@router.get("/teams/{item_id}", response_model=list[Metric])
def team_summary(item_id: ItemId, workspace_id: WorkspaceId, db: DB, side: Side = "ALL", last_n: Limit = None):
    metrics = summaries(db, workspace_id, item_id, item_id, side, side, last_n)[item_id]
    if not metrics:
        raise HTTPException(404, "Equipo no encontrado en este espacio.")
    return metrics


@router.get("/comparison", response_model=Comparison)
def comparison(first: TeamId, second: TeamId, workspace_id: WorkspaceId, db: DB,
               first_side: Side = "HOME", second_side: Side = "AWAY", last_n: Limit = None):
    if first == second:
        raise HTTPException(422, "Selecciona dos equipos distintos.")
    data = summaries(db, workspace_id, first, second, first_side, second_side, last_n)
    if not data[first] or not data[second]:
        raise HTTPException(404, "Equipo no encontrado en este espacio.")
    equal = [a["code"] for a, b in zip(data[first], data[second], strict=True)
             if a["average"] is not None and a["average"] == b["average"]]
    return {"first": data[first], "second": data[second], "coincidences": equal}


@router.get("/head-to-head", response_model=list[Encounter])
def head_to_head(first: TeamId, second: TeamId, workspace_id: WorkspaceId, db: DB):
    check_pair(db, workspace_id, first, second)
    return db.execute(HEAD_TO_HEAD, {"workspace": workspace_id, "first": first, "second": second}).mappings().all()

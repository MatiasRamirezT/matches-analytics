from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response, UploadFile
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.access import visible_workspace
from app.db.session import get_db
from app.models.competition import Competition
from app.models.team import Team
from app.models.workspace import Workspace
from app.storage.logos import discard_logo, managed_path, normalize_logo, store_logo


DB = Annotated[Session, Depends(get_db)]
WorkspaceId = Annotated[int, Depends(visible_workspace)]
ItemId = Annotated[int, Path(gt=0, le=2147483647)]
CatalogModel = type[Team] | type[Competition]


class CatalogName(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150, pattern=r"^[^\x00]+$")]


class CatalogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    workspace_id: int
    name: str


class TeamRead(CatalogRead):
    logo_path: str | None


def require_workspace(db: Session, workspace_id: int) -> None:
    if db.get(Workspace, workspace_id) is None:
        raise HTTPException(404, "El espacio de trabajo no existe.")


def get_item(db: Session, model: CatalogModel, workspace_id: int, item_id: int, *, lock: bool = False, shared: bool = False):
    query = select(model).where(model.workspace_id == workspace_id, model.id == item_id)
    if lock or shared:
        query = query.with_for_update(read=shared)
    item = db.scalar(query)
    if item is None:
        raise HTTPException(404, "Registro no encontrado en este espacio.")
    return item


def commit_catalog(db: Session, duplicate_detail: str = "Ya existe un registro con ese nombre en este espacio.") -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        code = getattr(exc.orig, "sqlstate", None)
        if code == "23505":
            raise HTTPException(409, duplicate_detail) from exc
        if code == "23503":
            constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", "")
            if constraint in {
                "fk_matches_workspace_id_competition_id_competitions",
                "fk_match_participants_workspace_id_team_id_teams",
            }:
                raise HTTPException(409, "No se puede eliminar: hay partidos asociados a este registro.") from exc
            raise HTTPException(409, "La operación entra en conflicto con un registro relacionado.") from exc
        raise


def catalog_router(path: str, label: str, model: CatalogModel, schema: type[CatalogRead]) -> APIRouter:
    router = APIRouter(prefix=path, tags=[label])

    @router.get("", response_model=list[schema], name=f"list_{model.__tablename__}")
    def list_items(db: DB, workspace_id: WorkspaceId):
        require_workspace(db, workspace_id)
        return db.scalars(select(model).where(model.workspace_id == workspace_id)
                          .order_by(model.name, model.id)).all()

    @router.post("", status_code=201, response_model=schema, name=f"create_{model.__tablename__}")
    def create_item(body: CatalogName, db: DB, workspace_id: WorkspaceId):
        require_workspace(db, workspace_id)
        item = model(workspace_id=workspace_id, name=body.name)
        db.add(item)
        commit_catalog(db)
        return item

    @router.get("/{item_id}", response_model=schema, name=f"read_{model.__tablename__}")
    def read_item(item_id: ItemId, db: DB, workspace_id: WorkspaceId):
        return get_item(db, model, workspace_id, item_id)

    @router.patch("/{item_id}", response_model=schema, name=f"rename_{model.__tablename__}")
    def rename_item(item_id: ItemId, body: CatalogName, db: DB, workspace_id: WorkspaceId):
        item = get_item(db, model, workspace_id, item_id, lock=True)
        item.name = body.name
        commit_catalog(db)
        return item

    @router.delete("/{item_id}", status_code=204, name=f"delete_{model.__tablename__}")
    def delete_item(item_id: ItemId, db: DB, workspace_id: WorkspaceId):
        item = get_item(db, model, workspace_id, item_id, lock=True)
        previous = item.logo_path if isinstance(item, Team) else None
        db.delete(item)
        commit_catalog(db)
        discard_logo(previous)
        return Response(status_code=204)

    return router


teams = catalog_router("/teams", "Equipos", Team, TeamRead)
competitions = catalog_router("/competitions", "Competiciones", Competition, CatalogRead)


@teams.post("/{item_id}/logo", response_model=TeamRead)
def upload_logo(item_id: ItemId, workspace_id: WorkspaceId, file: UploadFile, db: DB):
    data = normalize_logo(file.file)
    item = get_item(db, Team, workspace_id, item_id, lock=True)
    previous = item.logo_path
    name = store_logo(data)
    item.logo_path = name
    try:
        db.flush()
    except Exception:
        discard_logo(name)
        raise
    # Si se pierde la conexión durante COMMIT, el resultado puede ser incierto.
    # Conservar ambos archivos hasta conocer el resultado protege el logo referenciado.
    db.commit()
    discard_logo(previous)
    return item


@teams.delete("/{item_id}/logo", status_code=204)
def remove_logo(item_id: ItemId, workspace_id: WorkspaceId, db: DB):
    item = get_item(db, Team, workspace_id, item_id, lock=True)
    previous = item.logo_path
    item.logo_path = None
    commit_catalog(db)
    discard_logo(previous)
    return Response(status_code=204)


@teams.get("/{item_id}/logo", responses={200: {"content": {"image/png": {}}}}, response_class=Response)
def read_logo(item_id: ItemId, workspace_id: WorkspaceId, db: DB):
    item = get_item(db, Team, workspace_id, item_id, shared=True)
    path = managed_path(item.logo_path)
    if path:
        try:
            return Response(path.read_bytes(), media_type="image/png", headers={"Cache-Control": "no-cache"})
        except FileNotFoundError:
            pass
    raise HTTPException(404, "El equipo no tiene un escudo disponible.")

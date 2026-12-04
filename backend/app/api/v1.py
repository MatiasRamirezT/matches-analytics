from fastapi import APIRouter

from app.api import analytics, catalogs, health, matches, workspaces


router = APIRouter(prefix="/api/v1")


@router.post("/owner/session", status_code=204, tags=["Propietario"])
def verify_owner():
    """La política global valida la clave antes de llegar a esta ruta."""


router.include_router(health.router)
router.include_router(workspaces.router)
router.include_router(catalogs.teams)
router.include_router(catalogs.competitions)
router.include_router(matches.router)
router.include_router(analytics.router)

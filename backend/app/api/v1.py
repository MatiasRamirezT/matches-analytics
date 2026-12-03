from fastapi import APIRouter

from app.api import catalogs, health, matches, workspaces


router = APIRouter(prefix="/api/v1")
router.include_router(health.router)
router.include_router(workspaces.router)
router.include_router(catalogs.teams)
router.include_router(catalogs.competitions)
router.include_router(matches.router)

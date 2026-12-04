from secrets import compare_digest
from typing import Annotated

from fastapi import HTTPException, Query, Request
from fastapi.responses import JSONResponse

from app.core.config import settings


async def access_policy(request: Request, call_next):
    """Decide before parsing uploads or opening a database session."""
    authorization = request.headers.get("Authorization", "")
    scheme, _, token = authorization.partition(" ")
    secret = settings.OWNER_TOKEN.get_secret_value()
    owner = bool(secret and scheme.lower() == "bearer" and
                 compare_digest(secret.encode(), token.encode()))
    request.state.owner = owner
    if not owner and (authorization or request.method not in {"GET", "HEAD", "OPTIONS"}):
        return JSONResponse({"detail": "Se requiere la clave del propietario."}, status_code=401,
                            headers={"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"})
    response = await call_next(request)
    # Las respuestas del propietario pueden contener espacios privados.
    if owner:
        response.headers["Cache-Control"] = "private, no-store"
    response.headers.add_vary_header("Authorization")
    return response


def visible_workspace(request: Request, workspace_id: Annotated[int, Query(gt=0, le=2147483647)]) -> int:
    if not request.state.owner and workspace_id != settings.PUBLIC_WORKSPACE_ID:
        raise HTTPException(404, "El espacio de trabajo no existe.")
    return workspace_id

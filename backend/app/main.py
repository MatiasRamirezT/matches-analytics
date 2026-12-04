import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, TimeoutError as PoolTimeoutError
from starlette.routing import NoMatchFound

from app.api.v1 import router
from app.core.access import access_policy
from app.core.config import settings


app = FastAPI(
    title=settings.APP_NAME,
    description="API REST para el análisis estadístico de fútbol.",
    version=settings.APP_VERSION,
)
app.middleware("http")(access_policy)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_headers=["Authorization", "Content-Type"],
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
)
app.include_router(router)


@app.exception_handler(OperationalError)
@app.exception_handler(PoolTimeoutError)
async def database_unavailable(request: Request, exc: Exception) -> JSONResponse:
    route = request.scope.get("route")
    path = getattr(route, "path", "API")
    if route is not None:
        try:
            # La resolución por nombre incluye los prefijos de los routers.
            path = request.app.url_path_for(route.name)
        except NoMatchFound:
            # En rutas parametrizadas se registra la plantilla sin valores.
            pass
    logging.getLogger(__name__).warning(
        "Base de datos no disponible en %s (%s)",
        path, type(exc).__name__,
    )
    return JSONResponse(status_code=503, content={"detail": "Database connection unavailable"})

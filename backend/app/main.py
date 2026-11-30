from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.db.session import engine


app = FastAPI(
    title=settings.APP_NAME,
    description="API REST para el análisis estadístico de fútbol.",
    version=settings.APP_VERSION,
)


@app.get("/api/v1/health")
def health_check():
    return {
        "status": "ok",
        "service": "matches-analytics-api",
        "version": settings.APP_VERSION,
    }


@app.get("/api/v1/health/database")
def database_health_check():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()

        return {
            "status": "ok",
            "database": result[0],
            "user": result[1],
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable",
        )
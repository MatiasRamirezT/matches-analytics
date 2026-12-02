from datetime import datetime, timezone
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError, TimeoutError as PoolTimeoutError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.main import app
from app.models.workspace import Workspace


@pytest.fixture
def session():
    return Mock(spec=Session)


@pytest.fixture
def client(session):
    app.dependency_overrides[get_db] = lambda: session
    try:
        with TestClient(app) as http:
            yield http
    finally:
        del app.dependency_overrides[get_db]


def test_service_health(client, session):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok", "service": "matches-analytics-api", "version": settings.APP_VERSION,
    }
    assert not session.mock_calls


def test_database_health(client, session):
    session.execute.return_value.one.return_value = ("test_database", "matches_app")
    response = client.get("/api/v1/health/database")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "test_database", "user": "matches_app"}


@pytest.mark.parametrize("path,method", [("health/database", "execute"), ("workspaces", "scalars")])
def test_database_unavailable(client, session, path, method):
    getattr(session, method).side_effect = OperationalError(None, None, RuntimeError("internal error"))
    response = client.get(f"/api/v1/{path}")
    assert response.status_code == 503
    assert response.json() == {"detail": "Database connection unavailable"}


def test_empty_catalog(client, session):
    session.scalars.return_value.all.return_value = []
    response = client.get("/api/v1/workspaces")
    assert response.status_code == 200
    assert response.json() == []


def test_pool_timeout_hides_details(client, session, caplog):
    session.scalars.side_effect = PoolTimeoutError("sensitive pool diagnostics")
    response = client.get("/api/v1/workspaces", params={"q": "private-query-value"})
    assert response.status_code == 503
    assert "sensitive pool diagnostics" not in response.text
    assert "sensitive pool diagnostics" not in caplog.text
    assert "private-query-value" not in caplog.text
    assert "/api/v1/workspaces" in caplog.text


def test_cors_local_frontend(client):
    origin = "http://localhost:5173"
    response = client.get("/api/v1/health", headers={"Origin": origin})
    assert response.headers["access-control-allow-origin"] == origin
    unknown = client.get("/api/v1/health", headers={"Origin": "https://unlisted.example"})
    assert "access-control-allow-origin" not in unknown.headers


def test_workspace_response(client, session):
    session.scalars.return_value.all.return_value = [
        Workspace(id=8, name="Personal", created_at=datetime(2026, 11, 30, tzinfo=timezone.utc))
    ]
    response = client.get("/api/v1/workspaces")
    assert response.status_code == 200
    assert response.json() == [{"id": 8, "name": "Personal", "created_at": "2026-11-30T00:00:00Z"}]

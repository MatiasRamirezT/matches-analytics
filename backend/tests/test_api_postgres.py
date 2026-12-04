from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.session import get_db
from app.main import app


def test_workspace_catalog_with_application_role(db_session, workspace_id, secondary_workspace_id, monkeypatch):
    monkeypatch.setattr(settings, "PUBLIC_WORKSPACE_ID", workspace_id)
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/workspaces")
    finally:
        del app.dependency_overrides[get_db]

    assert response.status_code == 200
    workspaces = response.json()
    selected = [(item["id"], item["name"]) for item in workspaces
                if item["id"] in (workspace_id, secondary_workspace_id)]
    assert selected == [(workspace_id, "Personal")]

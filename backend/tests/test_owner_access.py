from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest
from pydantic import SecretStr

from app.core.config import settings
from app.db.session import get_db
from app.main import app


@pytest.fixture
def call(monkeypatch):
    monkeypatch.setattr(settings, "OWNER_TOKEN", SecretStr("fixture-key"))
    monkeypatch.setattr(settings, "PUBLIC_WORKSPACE_ID", 1)
    db = Mock()
    db.scalars.return_value.all.return_value = []
    app.dependency_overrides[get_db] = lambda: db

    try:
        with TestClient(app) as http:
            def request(method, path, **kwargs):
                return http.request(method, "/api/v1" + path, **kwargs)
            yield request
    finally:
        del app.dependency_overrides[get_db]


@pytest.mark.parametrize("method,path", [
    ("POST", "/teams"), ("PATCH", "/teams/7"), ("DELETE", "/teams/7"),
    ("POST", "/teams/7/logo"), ("DELETE", "/teams/7/logo"),
    ("POST", "/competitions"), ("PATCH", "/competitions/7"), ("DELETE", "/competitions/7"),
    ("POST", "/matches"), ("PUT", "/matches/7"), ("DELETE", "/matches/7"), ("POST", "/stat-types"),
])
def test_public_write_is_denied(call, method, path):
    assert call(method, path + "?workspace_id=1").status_code == 401


@pytest.mark.parametrize("path", [
    "/teams", "/teams/7/logo", "/matches/7", "/analytics/comparison?first=1&second=2",
    "/analytics/teams/7", "/analytics/head-to-head?first=1&second=2",
])
def test_workspace_visibility(call, path):
    assert call("GET", path, params=dict(workspace_id=2, first=1, second=2)).status_code == 404


def test_owner_verification(call, monkeypatch):
    assert call("POST", "/owner/session", headers={"Authorization": "Bearer wrong"}).status_code == 401
    auth = {"Authorization": "Bearer fixture-key"}
    assert call("POST", "/owner/session", headers=auth).status_code == 204
    response = call("GET", "/workspaces", headers=auth)
    assert response.status_code == 200
    assert "no-store" in response.headers["Cache-Control"]
    monkeypatch.setattr(settings, "OWNER_TOKEN", SecretStr(""))
    assert call("POST", "/owner/session", headers=auth).status_code == 401
    assert call("GET", "/workspaces").status_code == 200

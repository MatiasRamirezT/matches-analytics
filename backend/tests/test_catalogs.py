from io import BytesIO

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.main import app
from app.storage.logos import MAX_BYTES, normalize_logo


@pytest.fixture
def client(db_session, secondary_workspace_id, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "LOGO_DIR", tmp_path)
    # Los commits de las rutas liberan savepoints dentro de la transacción
    # externa de la prueba. db_session revierte también esas escrituras.
    connection = db_session.connection()

    def isolated_db():
        with Session(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False) as session:
            yield session

    app.dependency_overrides[get_db] = isolated_db
    try:
        with TestClient(app) as http:
            yield http
    finally:
        del app.dependency_overrides[get_db]
        # Liberar las referencias antes de que el migrador limpie el segundo espacio.
        db_session.rollback()


def image_bytes(fmt="PNG"):
    stream = BytesIO()
    Image.new("RGB", (640, 320), "navy").save(stream, fmt)
    return stream.getvalue()


@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "WEBP"])
def test_logo_normalization(fmt):
    output = normalize_logo(BytesIO(image_bytes(fmt)))
    with Image.open(BytesIO(output)) as image:
        assert image.format == "PNG"
        assert image.size == (512, 256)


@pytest.mark.parametrize(("payload", "status"), [(b"invalid", 422), (b"x" * (MAX_BYTES + 1), 413)])
def test_logo_rejects_invalid_bytes(payload, status):
    with pytest.raises(HTTPException) as failure:
        normalize_logo(BytesIO(payload))
    assert failure.value.status_code == status


@pytest.mark.parametrize("resource", ["teams", "competitions"])
def test_catalog_lifecycle(client, resource, workspace_id, secondary_workspace_id):
    path = f"/api/v1/{resource}"
    scope = {"workspace_id": workspace_id}
    other = {"workspace_id": secondary_workspace_id}
    assert client.post(path, params=scope, json={"name": "   "}).status_code == 422
    response = client.post(path, params=scope, json={"name": "  Capital  "})
    assert response.status_code == 201
    item = response.json()
    assert item["name"] == "Capital"
    detail = f"{path}/{item['id']}"
    assert client.get(detail, params=scope).json() == item
    assert client.post(path, params=scope, json={"name": "CAPITAL"}).status_code == 409
    assert client.post(path, params=other, json={"name": "Capital"}).status_code == 201
    assert item in client.get(path, params=scope).json()
    assert item not in client.get(path, params=other).json()
    assert client.get(detail, params=other).status_code == 404
    assert client.patch(detail, params=other, json={"name": "X"}).status_code == 404
    assert client.delete(detail, params=other).status_code == 404
    assert client.patch(detail, params=scope, json={"name": "Capital FC"}).json()["name"] == "Capital FC"
    assert client.delete(detail, params=scope).status_code == 204
    assert client.get(detail, params=scope).status_code == 404


def test_delete_protects_match_history(client, complete_match_id, team_ids, competition_id, workspace_id):
    for resource, item_id in [("teams", team_ids[0]), ("competitions", competition_id)]:
        url = f"/api/v1/{resource}/{item_id}"
        scope = {"workspace_id": workspace_id}
        assert client.delete(url, params=scope).status_code == 409
        assert client.get(url, params=scope).status_code == 200


def test_team_logo_lifecycle(client, workspace_id, secondary_workspace_id, tmp_path):
    scope = {"workspace_id": workspace_id}
    other = {"workspace_id": secondary_workspace_id}
    item = client.post("/api/v1/teams", params=scope, json={"name": "Escudos"}).json()
    team = f"/api/v1/teams/{item['id']}"
    logo = team + "/logo"
    files = {"file": ("escudo.jpg", image_bytes("JPEG"), "image/jpeg")}
    assert client.get(logo, params=scope).status_code == 404
    assert client.post(logo, params=other, files=files).status_code == 404
    first = client.post(logo, params=scope, files=files)
    assert first.status_code == 200
    name = first.json()["logo_path"]
    assert (tmp_path / name).is_file()
    bad = {"file": ("falso.png", b"invalid", "image/png")}
    assert client.post(logo, params=scope, files=bad).status_code == 422
    assert client.get(logo, params=other).status_code == 404
    saved = client.get(logo, params=scope)
    assert saved.headers["content-type"] == "image/png"
    assert saved.content == (tmp_path / name).read_bytes()
    second = client.post(logo, params=scope, files=files)
    assert second.status_code == 200
    assert not (tmp_path / name).exists()
    assert (tmp_path / second.json()["logo_path"]).is_file()
    assert client.delete(logo, params=other).status_code == 404
    assert client.delete(logo, params=scope).status_code == 204
    assert client.get(team, params=scope).json()["logo_path"] is None
    assert client.get(logo, params=scope).status_code == 404
    assert list(tmp_path.iterdir()) == []
    assert client.post(logo, params=scope, files=files).status_code == 200
    assert client.delete(team, params=scope).status_code == 204
    assert list(tmp_path.iterdir()) == []

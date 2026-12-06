from copy import deepcopy
from decimal import Decimal

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import text

from app.models.stat_type import StatType
from app.schemas.matches import MatchInput
from app.services.matches import validate_stats


def payload(competition=1, teams=(1, 2)):
    return {
        "played_on": "2026-11-25", "competition_id": competition,
        "home": {"team_id": teams[0], "goals": 0, "statistics": {"corners": "0", "possession": "42.75"}},
        "away": {"team_id": teams[1], "goals": 1},
    }


@pytest.mark.parametrize("bad", ["0.001", "-1", "NaN", "Infinity", "10000000000"])
def test_precision_before_postgres_conversion(bad):
    data = payload()
    data["home"]["statistics"]["possession"] = bad
    with pytest.raises(ValidationError):
        MatchInput.model_validate(data)


@pytest.mark.parametrize("change", ["same_team", "invalid_date", "negative_goals", "boolean_goals", "missing_goals"])
def test_invalid_match_contract(change):
    data = payload()
    if change == "same_team":
        data["away"]["team_id"] = data["home"]["team_id"]
    elif change == "invalid_date":
        data["played_on"] = "2025-02-29"
    elif change == "negative_goals":
        data["home"]["goals"] = -1
    elif change == "boolean_goals":
        data["home"]["goals"] = True
    else:
        del data["home"]["goals"]
    with pytest.raises(ValidationError):
        MatchInput.model_validate(data)


@pytest.mark.parametrize("values", [{"corners": "1.5"}, {"possession": 101}, {"missing": 1},
                                     {"archived": 0}, {"shots_on_target": 3, "total_shots": 2}])
def test_catalog_rules(values):
    types = {
        code: StatType(code=code, name=code, value_kind="DECIMAL" if code == "possession" else "INTEGER",
                       min_value=0, max_value=100 if code == "possession" else None, is_active=code != "archived")
        for code in ["corners", "possession", "archived", "shots_on_target", "total_shots"]
    }
    data = payload()
    data["home"]["statistics"] = values
    with pytest.raises(HTTPException) as error:
        validate_stats(MatchInput.model_validate(data).home, types)
    assert error.value.status_code == 422


def test_match_http_lifecycle(client, db_session, competition_id, team_ids, workspace_id, secondary_workspace_id):
    scope = {"workspace_id": workspace_id}
    other = {"workspace_id": secondary_workspace_id}
    url = "/api/v1/matches"
    catalog = client.get("/api/v1/stat-types").json()
    assert any(item["code"] == "corners" and item["is_active"] for item in catalog)
    data = payload(competition_id, team_ids)
    response = client.post(url, params=scope, json=data)
    assert response.status_code == 201, response.text
    first = response.json()
    assert first["home"]["goals"] == 0
    assert Decimal(first["home"]["statistics"]["corners"]) == 0
    assert first["away"]["statistics"] == {}
    detail = f"{url}/{first['id']}"
    assert first in client.get(url, params=scope).json()
    assert first not in client.get(url, params=other).json()
    assert client.get(detail, params=other).status_code == 404
    assert client.put(detail, params=other, json=data).status_code == 404
    assert client.delete(detail, params=other).status_code == 404
    assert client.post(url, params=other, json=data).status_code == 422
    modified = deepcopy(data)
    modified["home"], modified["away"] = modified["away"], modified["home"]
    modified["away"]["statistics"] = {"shots_on_target": 0}
    version = {**scope, "expected_updated_at": first["updated_at"]}
    saved = client.put(detail, params=version, json=modified)
    assert saved.status_code == 200, saved.text
    assert saved.json()["home"]["team_id"] == team_ids[1]
    assert set(saved.json()["away"]["statistics"]) == {"shots_on_target"}
    assert client.put(detail, params=version, json=data).status_code == 409
    assert client.delete(detail, params=version).status_code == 409
    assert client.get(detail, params=scope).json() == saved.json()
    assert client.delete(detail, params=scope).status_code == 204
    assert client.get(detail, params=scope).status_code == 404
    for table in ["match_participants", "match_stat_values"]:
        assert db_session.scalar(text(f"SELECT count(*) FROM analytics.{table} WHERE match_id=:id"), {"id": first["id"]}) == 0


def test_duplicate_fixture_on_create_and_edit(client, competition_id, team_ids, workspace_id):
    scope = {"workspace_id": workspace_id}
    url = "/api/v1/matches"
    data = payload(competition_id, team_ids)
    first = client.post(url, params=scope, json=data)
    assert first.status_code == 201
    first_id = first.json()["id"]
    expected_detail = f"Ya existe el partido #{first_id} entre estos equipos en esa fecha."
    duplicate = client.post(url, params=scope, json=data)
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == expected_detail

    reverse = deepcopy(data)
    reverse["home"], reverse["away"] = reverse["away"], reverse["home"]
    reverse["home"]["goals"] = 4
    assert client.post(url, params=scope, json=reverse).status_code == 409
    other_date = dict(reverse, played_on="2026-11-26")
    second = client.post(url, params=scope, json=other_date)
    assert second.status_code == 201
    detail = f"{url}/{second.json()['id']}"
    assert client.put(detail, params=scope, json=reverse).status_code == 409
    assert client.get(detail, params=scope).json() == second.json()
    assert client.delete(f"{url}/{first_id}", params=scope).status_code == 204
    assert client.put(detail, params=scope, json=reverse).status_code == 200


def test_failed_edit_rolls_back_header_and_children(client, db_session, competition_id, team_ids, workspace_id):
    scope = {"workspace_id": workspace_id}
    data = payload(competition_id, team_ids)
    first = client.post("/api/v1/matches", params=scope, json=data).json()
    detail = f"/api/v1/matches/{first['id']}"
    # Adelantar los triggers en esta transacción de prueba provoca un fallo
    # real de PostgreSQL tras escribir la fecha, al intercambiar participantes.
    db_session.execute(text("SET CONSTRAINTS ALL IMMEDIATE"))
    data["played_on"] = "2026-11-26"
    data["home"], data["away"] = data["away"], data["home"]
    assert client.put(detail, params=scope, json=data).status_code == 422
    assert client.get(detail, params=scope).json() == first

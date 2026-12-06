from app.core.config import settings


def test_comparison_known_results(client, team_ids, competition_id, workspace_id, secondary_workspace_id, monkeypatch):
    monkeypatch.setattr(settings, "PUBLIC_WORKSPACE_ID", workspace_id)
    a, b = team_ids
    scope = {"workspace_id": workspace_id}
    api = "/api/v1"
    third = client.post(api + "/teams", params=scope, json={"name": "Tercero"}).json()["id"]
    pair = dict(scope, first=a, second=b)
    summary_url = api + "/analytics/comparison"
    assert all(m["sample_size"] == 0 and m["average"] is None
               for m in client.get(summary_url, params=pair).json()["first"])

    def play(day, home, away, gh, ga, corners=None, away_corners=None):
        def stats(value):
            return {} if value is None else {"corners": value}
        response = client.post(api + "/matches", params=scope, json={
            "played_on": day, "competition_id": competition_id,
            "home": {"team_id": home, "goals": gh, "statistics": stats(corners)},
            "away": {"team_id": away, "goals": ga, "statistics": stats(away_corners)},
        })
        assert response.status_code == 201, response.text
        return response.json()["id"]

    old = play("2026-02-01", a, b, 2, 1, 0, 10)
    play("2026-02-02", a, third, 7, 0, 8)
    newer = play("2026-02-02", a, b, 0, 0)
    reverse = play("2026-02-03", b, a, 4, 3, 2)
    client.headers.pop("Authorization")
    result = client.get(summary_url, params=pair).json()
    first = {m["code"]: m for m in result["first"]}
    assert (first["goals_for"]["average"], first["goals_for"]["sample_size"]) == (3, 3)
    assert (first["goals_against"]["average"], first["goals_against"]["sample_size"]) == (0.33, 3)
    assert (first["corners"]["average"], first["corners"]["sample_size"]) == (4, 2)
    lines = {line["code"]: line for line in result["coincidences"]}
    assert lines["corners"]["first_hits"] == lines["corners"]["second_hits"] == 1
    assert lines.keys().isdisjoint({"total_shots", "goals_for", "goals_against"})
    totals = [line for line in result["coincidences"] if line["code"] == "match_corners"]
    assert all(line["first_sample"] == line["second_sample"] == 1 for line in totals)
    assert {(line["direction"], line["threshold"]): (line["first_hits"], line["second_hits"]) for line in totals} == {
        ("over", 7.5): (1, 1), ("over", 8.5): (1, 1), ("over", 9.5): (1, 1),
        ("under", 9.5): (0, 0), ("under", 10.5): (1, 1), ("under", 11.5): (1, 1),
    }
    assert "match_corners" not in first
    assert "possession" not in lines
    latest = client.get(summary_url, params=dict(pair, last_n=1)).json()
    assert latest["first"][0]["average"] == 0
    assert next(m for m in latest["first"] if m["code"] == "corners")["sample_size"] == 0
    assert latest["coincidences"] == []
    overall = client.get(api + f"/analytics/teams/{a}", params=dict(scope, side="ALL")).json()
    assert (overall[0]["average"], overall[0]["sample_size"]) == (3, 4)
    h2h = client.get(api + "/analytics/head-to-head", params=pair).json()
    assert [row["match_id"] for row in h2h] == [reverse, newer, old]
    assert (h2h[0]["first_side"], h2h[0]["first_goals"], h2h[0]["second_goals"]) == ("AWAY", 3, 4)
    assert client.get(summary_url, params=dict(pair, second=a)).status_code == 422
    assert client.get(summary_url, params=dict(pair, last_n=0)).status_code == 422
    assert client.get(summary_url, params=dict(pair, workspace_id=secondary_workspace_id)).status_code == 404


def test_custom_metric_workflow(client, team_ids, competition_id, workspace_id):
    definition = {"code": "pressures", "name": "Presiones", "value_kind": "INTEGER", "unit": "count"}
    url = "/api/v1/stat-types"
    created = client.post(url, json=definition)
    assert created.status_code == 201, created.text
    code = created.json()["code"]
    assert code == "custom_pressures"
    duplicate = client.post(url, json=definition)
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "Ya existe una métrica global con ese código."
    scope = {"workspace_id": workspace_id}
    a, b = team_ids
    body = {"played_on": "2026-02-01", "competition_id": competition_id,
            "home": {"team_id": a, "goals": 1, "statistics": {code: 0}},
            "away": {"team_id": b, "goals": 0}}
    saved = client.post("/api/v1/matches", params=scope, json=body)
    assert saved.status_code == 201, saved.text
    body["home"]["statistics"][code] = 4
    assert client.put("/api/v1/matches/" + str(saved.json()["id"]), params=scope, json=body).status_code == 200
    summary = client.get(f"/api/v1/analytics/teams/{a}", params=scope).json()
    metric = next(m for m in summary if m["code"] == code)
    assert (metric["average"], metric["sample_size"]) == (4, 1)

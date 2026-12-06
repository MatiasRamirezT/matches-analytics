from sqlalchemy import text
from sqlalchemy.orm import Session


# Filtrar la condición antes de numerar. El id desempata fechas iguales.
# Los goles se agregan independientemente de las métricas opcionales.
SUMMARY = text("""
    WITH ranked AS (
        SELECT h.*, ROW_NUMBER() OVER (
            PARTITION BY team_id ORDER BY played_on DESC, match_id DESC
        ) AS position
        FROM analytics.team_match_history h
        WHERE workspace_id = :workspace AND
              ((team_id = :first AND (:first_side = 'ALL' OR side = :first_side)) OR
               (team_id = :second AND (:second_side = 'ALL' OR side = :second_side)))
    ), sample AS (
        SELECT * FROM ranked WHERE position <= COALESCE(:limit, position)
    ), observations AS (
        SELECT team_id, 'goals_for' AS code, goals_for AS value FROM sample
        UNION ALL
        SELECT team_id, 'goals_against', goals_against FROM sample
        UNION ALL
        SELECT s.team_id, t.code, v.value FROM sample s
        JOIN analytics.match_stat_values v ON v.match_id = s.match_id AND v.side = s.side
        JOIN analytics.stat_types t ON t.id = v.stat_type_id
        UNION ALL
        SELECT s.team_id, 'match_corners', home.value + away.value
        FROM sample s
        JOIN analytics.stat_types t ON t.code = 'corners'
        JOIN analytics.match_stat_values home ON home.match_id = s.match_id
            AND home.stat_type_id = t.id AND home.side = 'HOME'
        JOIN analytics.match_stat_values away ON away.match_id = s.match_id
            AND away.stat_type_id = t.id AND away.side = 'AWAY'
    ), metrics AS (
        SELECT 'goals_for' AS code, 'Goles a favor' AS name, 'count' AS unit, -2 AS ordinal
        UNION ALL SELECT 'goals_against', 'Goles en contra', 'count', -1
        UNION ALL SELECT code, name, unit, id FROM analytics.stat_types
    ), corner_lines(direction, threshold) AS (
        VALUES ('over', 7.5), ('over', 8.5), ('over', 9.5),
               ('under', 9.5), ('under', 10.5), ('under', 11.5)
    ), lines AS (
        SELECT metrics.*, 'over' AS direction, CASE
            WHEN code IN ('total_shots', 'goals_for', 'goals_against') THEN NULL
            WHEN unit = 'percent' THEN 50
            WHEN code = 'corners' THEN 4.5
            WHEN code = 'shots_on_target' THEN 3.5
            WHEN code = 'fouls' THEN 9.5
            WHEN code = 'yellow_cards' THEN 1.5
            ELSE 0.5 END AS threshold
        FROM metrics
        UNION ALL
        SELECT 'match_corners', 'Córners totales del partido', 'count', -3, direction, threshold
        FROM corner_lines
    )
    SELECT team.id AS team_id, m.code, m.name, m.unit, m.threshold, m.direction,
           COUNT(o.value) FILTER (WHERE (m.direction = 'over' AND o.value > m.threshold)
                                     OR (m.direction = 'under' AND o.value < m.threshold)) AS hits,
           ROUND(AVG(o.value), 2) AS average, COUNT(o.value) AS sample_size
    FROM analytics.teams team CROSS JOIN lines m
    LEFT JOIN observations o ON o.team_id = team.id AND o.code = m.code
    WHERE team.workspace_id = :workspace AND team.id IN (:first, :second)
    GROUP BY team.id, m.ordinal, m.code, m.name, m.unit, m.threshold, m.direction
    ORDER BY team.id, m.ordinal, m.direction, m.threshold
""")

HEAD_TO_HEAD = text("""
    SELECT match_id, played_on, side AS first_side, goals_for AS first_goals,
           goals_against AS second_goals
    FROM analytics.team_match_history
    WHERE workspace_id = :workspace AND team_id = :first AND opponent_id = :second
    ORDER BY played_on DESC, match_id DESC
""")


def summaries(db: Session, workspace: int, first: int, second: int, first_side: str,
              second_side: str, limit: int | None):
    rows = db.execute(SUMMARY, {"workspace": workspace, "first": first, "second": second,
                                "first_side": first_side, "second_side": second_side,
                                "limit": limit}).mappings()
    result = {first: [], second: []}
    for row in rows:
        result[row["team_id"]].append(dict(row))
    return result

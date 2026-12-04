"""Medir las consultas de la API en PostgreSQL aislado: python -m scripts.benchmark_analytics."""

import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
from tempfile import NamedTemporaryFile

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from app.core.config import settings
from app.services.analytics import HEAD_TO_HEAD, SUMMARY


BASELINE = "1d2ac44e719f"
INDEX_REVISION = "4e91ad7c13b2"
INDEX = "ix_match_participants_team_id_side"
ROOT = Path(__file__).resolve().parents[1]
TABLES = ("workspaces", "teams", "competitions", "matches", "match_participants", "stat_types", "match_stat_values")


def seed(conn, per_space):
    """Dos ligas con 64 equipos. Las referencias usan los ids reales de PostgreSQL."""
    conn.execute(text("""
        CREATE TABLE analytics.bench_schedule (
            id integer, n integer, workspace_id integer, competition_id integer,
            home_id integer, away_id integer
        )
    """))
    for league in (1, 2):
        workspace = conn.scalar(text("INSERT INTO analytics.workspaces (name) VALUES (:name) RETURNING id"),
                                {"name": f"Liga de volumen {league}"})
        competition = conn.scalar(text("""
            INSERT INTO analytics.competitions (workspace_id, name) VALUES (:workspace, 'Copa') RETURNING id
        """), {"workspace": workspace})
        teams = conn.execute(text("""
            INSERT INTO analytics.teams (workspace_id, name)
            SELECT :workspace, 'Equipo ' || lpad(n::text, 2, '0') FROM generate_series(0, 63) AS t(n)
            RETURNING name, id
        """), {"workspace": workspace}).all()
        ids = [row.id for row in sorted(teams)]
        if league == 1:
            pair = {"workspace": workspace, "first": ids[0], "second": ids[1]}
        conn.execute(text("""
            INSERT INTO analytics.bench_schedule
            SELECT nextval(pg_get_serial_sequence('analytics.matches', 'id')), n, :workspace, :competition,
                   (CAST(:teams AS integer[]))[1 + n % 64],
                   (CAST(:teams AS integer[]))[1 + (n % 64 + 1 + (n / 64) % 63) % 64]
            FROM generate_series(0, :size - 1) AS t(n)
        """), {"workspace": workspace, "competition": competition, "teams": ids, "size": per_space})

    conn.execute(text("""
        INSERT INTO analytics.matches (id, workspace_id, competition_id, played_on)
        SELECT id, workspace_id, competition_id, DATE '2020-01-01' + n / 8 FROM analytics.bench_schedule
    """))
    conn.execute(text("""
        INSERT INTO analytics.match_participants (workspace_id, match_id, side, team_id, goals)
        SELECT workspace_id, id, p.side, p.team_id, p.goals FROM analytics.bench_schedule
        CROSS JOIN LATERAL (VALUES ('HOME', home_id, (n + n / 64) % 5),
                                    ('AWAY', away_id, (n / 3 + 1) % 4)) AS p(side, team_id, goals)
    """))
    conn.execute(text("""
        INSERT INTO analytics.match_stat_values (match_id, side, stat_type_id, value)
        SELECT s.id, p.side, st.id, metric.value FROM analytics.bench_schedule s
        CROSS JOIN (VALUES ('HOME', 0), ('AWAY', 1)) AS p(side, bias)
        CROSS JOIN LATERAL (VALUES
            ('corners', (s.n + bias) % 13, (s.n + bias) % 5 <> 0),
            ('total_shots', 4 + (s.n + bias) % 15, true),
            ('shots_on_target', (s.n + bias) % 5, true),
            ('possession', CASE WHEN bias = 0 THEN 30 + s.n % 41 ELSE 70 - s.n % 41 END, s.n % 3 <> 0)
        ) AS metric(code, value, observed)
        JOIN analytics.stat_types st ON st.code = metric.code
        WHERE metric.observed
    """))
    # Ejecutar también los triggers diferidos antes de medir o crear el índice.
    conn.exec_driver_sql("SET CONSTRAINTS ALL IMMEDIATE")
    for table in TABLES:
        conn.exec_driver_sql(f"ANALYZE analytics.{table}")
    counts = {table: conn.exec_driver_sql(f"SELECT count(*) FROM analytics.{table}").scalar_one() for table in TABLES}
    if counts["matches"] != 2 * per_space or counts["match_participants"] != 4 * per_space:
        raise RuntimeError("El volumen generado no coincide con el calendario.")
    return pair, counts


def cases(pair):
    general = dict(pair, first_side="ALL", second_side="ALL", limit=None)
    return {
        "promedios_generales": (SUMMARY, general),
        "ultimos_5_por_condicion": (SUMMARY, dict(general, first_side="HOME", second_side="AWAY", limit=5)),
        "historial_directo": (HEAD_TO_HEAD, pair),
    }


def measure(conn, queries, repetitions):
    records = {}
    results = {}
    for name, (query, params) in queries.items():
        # La ejecución ordinaria calienta el caso y conserva la respuesta completa para compararla.
        results[name] = [tuple(row) for row in conn.execute(query, params)]
        if not results[name]:
            raise RuntimeError(f"El calendario de prueba debe producir filas para {name}.")
        statement = text("EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) " + query.text)
        plans = [conn.scalar(statement, params)[0] for _ in range(repetitions)]
        records[name] = {
            "mediana_ms": median(plan["Execution Time"] for plan in plans),
            "mediana_bloques_compartidos": median(plan["Plan"]["Shared Hit Blocks"] + plan["Plan"]["Shared Read Blocks"]
                                                  for plan in plans),
            "mediana_bloques_hit": median(plan["Plan"]["Shared Hit Blocks"] for plan in plans),
            "mediana_bloques_read": median(plan["Plan"]["Shared Read Blocks"] for plan in plans),
            "filas": len(results[name]),
            "huella_filas": hashlib.sha256(json.dumps(results[name], default=str).encode()).hexdigest(),
            "parametros": params, "planes": plans,
        }
    return records, results


def run(per_space, repetitions):
    if settings.DB_HOST != "db_bench":
        raise ValueError("Ejecuta este comando con el servicio benchmark y su base db_bench.")
    engine = create_engine(settings.database_url, connect_args={"prepare_threshold": None})
    try:
        # Al cerrar la conexión se revierte toda la transacción, incluido el esquema migrado.
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT pg_advisory_xact_lock(701707)")
            if conn.scalar(text("SELECT to_regclass('analytics.alembic_version')")) is not None:
                raise RuntimeError("db_bench ya contiene migraciones. Se requiere la instancia vacía de benchmark.")
            conn.exec_driver_sql("SET LOCAL ROLE matches_migrator")
            cfg = Config(str(ROOT / "alembic.ini"))
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, BASELINE)
            print(f"Generando {per_space} partidos por liga y validando restricciones…", flush=True)
            pair, counts = seed(conn, per_space)
            queries = cases(pair)
            conn.exec_driver_sql("SET LOCAL ROLE matches_app")
            print("Midiendo las consultas originales…", flush=True)
            before, baseline_rows = measure(conn, queries, repetitions)
            conn.exec_driver_sql("SET LOCAL ROLE matches_migrator")
            command.upgrade(cfg, INDEX_REVISION)
            ddl = conn.scalar(text("SELECT pg_get_indexdef(to_regclass(:name))"), {"name": "analytics." + INDEX})
            index_bytes = conn.scalar(text("SELECT pg_relation_size(to_regclass(:name))"), {"name": "analytics." + INDEX})
            conn.exec_driver_sql("SET LOCAL ROLE matches_app")
            print("Repitiendo las consultas con el índice candidato…", flush=True)
            after, indexed_rows = measure(conn, queries, repetitions)
            if baseline_rows != indexed_rows:
                raise RuntimeError("Las consultas devolvieron resultados distintos después de crear el índice.")
            return {
                "postgresql": conn.exec_driver_sql("SHOW server_version").scalar_one(),
                "rol_consultas": conn.exec_driver_sql("SELECT current_user").scalar_one(),
                "revision_base": BASELINE, "filas_por_tabla": counts, "repeticiones": repetitions,
                "indice_candidato": ddl, "indice_bytes": index_bytes, "resultados_identicos": True,
                "antes": before, "despues": after,
            }
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches-per-space", type=int, default=8000, help="Partidos en cada una de las dos ligas")
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("/results/fase-7.json"))
    args = parser.parse_args()
    if not 128 <= args.matches_per_space <= 100000 or not 3 <= args.repetitions <= 30:
        parser.error("Usa entre 128 y 100000 partidos por liga y entre 3 y 30 repeticiones.")
    report = run(args.matches_per_space, args.repetitions)
    with NamedTemporaryFile("w", dir=args.output.parent, delete=False, encoding="utf-8") as output:
        temporary = Path(output.name)
        try:
            json.dump(report, output, ensure_ascii=False, indent=2)
            output.write("\n")
        except Exception:
            output.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(args.output)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"PostgreSQL {report['postgresql']} | {report['filas_por_tabla']['matches']} partidos | {report['rol_consultas']}")
    print("Consulta                       Antes (ms)  Después (ms)  Bloques hit+read antes/después")
    for name, before in report["antes"].items():
        after = report["despues"][name]
        print(f"{name:<30} {before['mediana_ms']:10.3f} {after['mediana_ms']:12.3f}  "
              f"{before['mediana_bloques_compartidos']}/{after['mediana_bloques_compartidos']}")
    print(f"Filas idénticas. Tamaño del índice: {report['indice_bytes']} bytes. Planes completos: {args.output}")


if __name__ == "__main__":
    main()

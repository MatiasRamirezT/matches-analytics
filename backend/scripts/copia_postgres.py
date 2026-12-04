"""Transferencia del esquema analytics mediante el cliente del contenedor db."""

import argparse
from datetime import datetime, timezone
from getpass import getpass
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ["docker", "compose", "exec", "-T"]


def local(command, *args, **kwargs):
    # El entorno de Compose ya contiene el administrador local.
    return subprocess.run(
        [*COMPOSE, "db", "sh", "-ec", 'export PGUSER="$POSTGRES_USER" PGDATABASE="$POSTGRES_DB"; exec "$@"',
         "sh", command, *args], cwd=ROOT, check=True, **kwargs,
    )


def remote_runner():
    host = os.environ.get("SUPABASE_DB_HOST")
    user = os.environ.get("SUPABASE_DB_USER")
    if not host or not user:
        raise ValueError("Define SUPABASE_DB_HOST y SUPABASE_DB_USER (rol matches_migrator).")
    env = dict(os.environ, PGHOST=host, PGUSER=user, PGDATABASE="postgres",
               PGPORT="5432", PGSSLMODE="require", PGCONNECT_TIMEOUT="15",
               PGPASSWORD=getpass("Contraseña del rol migrador en Supabase: "))
    flags = []
    for key in ("PGHOST", "PGUSER", "PGDATABASE", "PGPORT", "PGSSLMODE", "PGCONNECT_TIMEOUT", "PGPASSWORD"):
        flags.extend(["-e", key])

    def run(command, *args, **kwargs):
        return subprocess.run([*COMPOSE, *flags, "db", command, *args],
                              cwd=ROOT, env=env, check=True, **kwargs)
    return run


def dump(run, path):
    with path.open("xb") as output:
        try:
            run("pg_dump", "--format=custom", "--schema=analytics", stdout=output)
            output.flush()
            with path.open("rb") as archive:
                local("pg_restore", "--list", stdin=archive, stdout=subprocess.DEVNULL)
        except BaseException:
            output.close()
            path.unlink()
            raise


def restore(run, path, *db_args):
    with path.open("rb") as archive:
        run("pg_restore", "--single-transaction", "--exit-on-error", "--no-owner",
            "--role=matches_migrator", *db_args, stdin=archive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("exportar-local", "importar-supabase", "copiar-a-local"))
    parser.add_argument("archivo", type=Path, nargs="?")
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    if args.action == "importar-supabase":
        if not args.archivo or not args.archivo.is_file():
            parser.error("Indica el archivo .dump exportado.")
        cloud = remote_runner()
        exists = cloud("psql", "-XAt", "-v", "ON_ERROR_STOP=1", "-c",
                       "SELECT to_regnamespace('analytics') IS NOT NULL", capture_output=True)
        if exists.stdout.strip() != b"f":
            raise ValueError("El destino ya tiene el esquema analytics. Importación cancelada.")
        restore(cloud, args.archivo, "--dbname=postgres")
        print("Esquema importado en Supabase.")
        return
    if args.archivo:
        parser.error("El archivo solo se indica para importar-supabase.")
    directory = ROOT / "backups"
    directory.mkdir(exist_ok=True)
    source = "local" if args.action == "exportar-local" else "supabase"
    path = directory / f"{source}_{stamp}.dump"
    dump(local if source == "local" else remote_runner(), path)
    print(path, flush=True)
    if source == "supabase":
        db = f"matches_copia_{stamp}"
        local("createdb", "--template=template0", "--owner=matches_migrator", db)
        restore(local, path, f"--dbname={db}")
        local("psql", "-X", "-v", "ON_ERROR_STOP=1", "-d", db, "-c",
              f"ALTER DATABASE {db} SET search_path TO analytics; SET ROLE matches_app; "
              "SELECT count(*) AS partidos_restaurados FROM analytics.matches")
        print(f"Copia restaurada en la base local {db}.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))

import os

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy import URL

from app.core.config import settings
from app.db.session import get_db
from app.main import app


@pytest.fixture(scope="session")
def test_engine():
    """
    Prepara la base de datos de pruebas
    mediante las migraciones de Alembic.
    """

    # Comprobar que estamos utilizando el servidor de pruebas.
    if settings.DB_HOST != "db_test":
        raise RuntimeError(
            "Las pruebas requieren el servidor db_test."
        )

    original_user = settings.DB_USER
    original_password = settings.DB_PASSWORD

    try:
        # Utilizar temporalmente el usuario de migraciones.
        settings.DB_USER = "matches_migrator"
        settings.DB_PASSWORD = os.environ["MIGRATION_DB_PASSWORD"]

        alembic_config = Config("alembic.ini")

        command.upgrade(alembic_config, "head")

    finally:
        # Restaurar las credenciales de la aplicación.
        settings.DB_USER = original_user
        settings.DB_PASSWORD = original_password

    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
    )

    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db_session(test_engine):
    """
    Proporciona una sesión independiente para cada prueba.
    Los cambios pendientes se revierten al finalizar.
    """

    with Session(test_engine) as session:
        try:
            yield session
        finally:
            session.rollback()

@pytest.fixture
def workspace_id(db_session):
    """Obtiene el espacio de trabajo inicial."""

    return db_session.execute(
        text("""
            SELECT id
            FROM analytics.workspaces
            WHERE name = :name
        """),
        {"name": "Personal"},
    ).scalar_one()

@pytest.fixture
def competition_id(db_session, workspace_id):
    """Crea una competición temporal para las pruebas."""

    return db_session.execute(
        text("""
            INSERT INTO analytics.competitions (
                workspace_id,
                name
            )
            VALUES (:workspace_id, :name)
            RETURNING id
        """),
        {
            "workspace_id": workspace_id,
            "name": "Liga de pruebas",
        },
    ).scalar_one()


@pytest.fixture
def team_ids(db_session, workspace_id):
    """Crea dos equipos temporales."""

    ids = []

    for name in ["Equipo Local", "Equipo Visitante"]:
        team_id = db_session.execute(
            text("""
                INSERT INTO analytics.teams (
                    workspace_id,
                    name
                )
                VALUES (:workspace_id, :name)
                RETURNING id
            """),
            {
                "workspace_id": workspace_id,
                "name": name,
            },
        ).scalar_one()

        ids.append(team_id)

    return tuple(ids)


@pytest.fixture
def match_id(db_session, workspace_id, competition_id):
    """Crea un partido temporal sin participantes."""

    return db_session.execute(
        text("""
            INSERT INTO analytics.matches (
                workspace_id,
                competition_id,
                played_on
            )
            VALUES (
                :workspace_id,
                :competition_id,
                CURRENT_DATE
            )
            RETURNING id
        """),
        {
            "workspace_id": workspace_id,
            "competition_id": competition_id,
        },
    ).scalar_one()

@pytest.fixture
def complete_match_id(
    db_session,
    match_id,
    workspace_id,
    team_ids,
):
    """Crea un partido válido con sus dos participantes."""

    for side, team_id, goals in [
        ("HOME", team_ids[0], 2),
        ("AWAY", team_ids[1], 1),
    ]:
        db_session.execute(
            text("""
                INSERT INTO analytics.match_participants (
                    match_id,
                    workspace_id,
                    team_id,
                    side,
                    goals
                )
                VALUES (
                    :match_id,
                    :workspace_id,
                    :team_id,
                    :side,
                    :goals
                )
            """),
            {
                "match_id": match_id,
                "workspace_id": workspace_id,
                "team_id": team_id,
                "side": side,
                "goals": goals,
            },
        )

    return match_id

@pytest.fixture
def secondary_workspace_id(test_engine):
    """Crea un espacio de trabajo secundario y lo elimina al finalizar."""

    migration_url = URL.create(
        drivername="postgresql+psycopg",
        username="matches_migrator",
        password=os.environ["MIGRATION_DB_PASSWORD"],
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        database=settings.DB_NAME,
    )

    migration_engine = create_engine(migration_url)

    try:
        with migration_engine.begin() as connection:
            workspace_id = connection.execute(
                text("""
                    INSERT INTO analytics.workspaces (name)
                    VALUES (:name)
                    RETURNING id
                """),
                {"name": "Workspace Secundario"},
            ).scalar_one()

        yield workspace_id

    finally:
        with migration_engine.begin() as connection:
            connection.execute(
                text("""
                    DELETE FROM analytics.workspaces
                    WHERE id = :id
                """),
                {"id": workspace_id},
            )

        migration_engine.dispose()


@pytest.fixture
def isolated_session(
    secondary_workspace_id,
    test_engine,
):
    """Proporciona una sesión para las pruebas entre espacios."""

    with Session(test_engine) as session:
        try:
            yield session
        finally:
            session.rollback()


@pytest.fixture
def client(db_session, secondary_workspace_id, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "LOGO_DIR", tmp_path)
    monkeypatch.setattr(settings, "OWNER_TOKEN", SecretStr("fixture-owner-key"))
    # Los commits de las rutas liberan savepoints dentro de la transacción
    # externa de la prueba. db_session revierte también esas escrituras.
    connection = db_session.connection()

    def isolated_db():
        with Session(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False) as session:
            yield session

    app.dependency_overrides[get_db] = isolated_db
    try:
        with TestClient(app, headers={"Authorization": "Bearer fixture-owner-key"}) as http:
            yield http
    finally:
        del app.dependency_overrides[get_db]
        # Liberar las referencias antes de que el migrador limpie el segundo espacio.
        db_session.rollback()

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def insert_team(db_session, workspace_id, name):
    """Inserta un equipo y devuelve su identificador."""

    return db_session.execute(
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


def test_create_valid_team(db_session, workspace_id):
    """Un equipo válido debe poder registrarse."""

    team_id = insert_team(
        db_session,
        workspace_id,
        "Real Madrid",
    )

    assert team_id > 0


def test_empty_team_name(db_session, workspace_id):
    """Un nombre vacío debe ser rechazado."""

    with pytest.raises(IntegrityError) as error:
        insert_team(db_session, workspace_id, "")

    assert error.value.orig.sqlstate == "23514"


def test_whitespace_team_name(db_session, workspace_id):
    """Un nombre compuesto por espacios debe ser rechazado."""

    with pytest.raises(IntegrityError) as error:
        insert_team(db_session, workspace_id, "   ")

    assert error.value.orig.sqlstate == "23514"


def test_duplicate_team_name(db_session, workspace_id):
    """Dos equipos con el mismo nombre no pueden coexistir."""

    insert_team(db_session, workspace_id, "Barcelona")

    with pytest.raises(IntegrityError) as error:
        insert_team(db_session, workspace_id, "Barcelona")

    assert error.value.orig.sqlstate == "23505"


def test_case_insensitive_team_name(
    db_session,
    workspace_id,
):
    """Las mayúsculas no deben permitir duplicados."""

    insert_team(db_session, workspace_id, "Liverpool")

    with pytest.raises(IntegrityError) as error:
        insert_team(db_session, workspace_id, "LIVERPOOL")

    assert error.value.orig.sqlstate == "23505"


def test_invalid_workspace(db_session):
    """El espacio de trabajo debe existir."""

    with pytest.raises(IntegrityError) as error:
        insert_team(db_session, -1, "Millonarios")

    assert error.value.orig.sqlstate == "23503"
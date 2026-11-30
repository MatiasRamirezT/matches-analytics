import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def insert_participant(
    db_session,
    match_id,
    workspace_id,
    team_id,
    side,
    goals,
):
    """Registra un participante en un partido."""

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


def test_valid_match(
    db_session,
    match_id,
    workspace_id,
    team_ids,
):
    """Un partido con dos participantes debe ser válido."""

    insert_participant(
        db_session,
        match_id,
        workspace_id,
        team_ids[0],
        "HOME",
        2,
    )

    insert_participant(
        db_session,
        match_id,
        workspace_id,
        team_ids[1],
        "AWAY",
        1,
    )

    # Ejecutar las restricciones diferidas sin hacer commit.
    db_session.execute(
        text("SET CONSTRAINTS ALL IMMEDIATE")
    )

    result = db_session.execute(
        text("""
            SELECT COUNT(*)
            FROM analytics.match_participants
            WHERE match_id = :match_id
        """),
        {"match_id": match_id},
    ).scalar_one()

    assert result == 2


def test_match_without_participants(db_session, match_id):
    """Un partido sin participantes debe ser rechazado."""

    with pytest.raises(IntegrityError) as error:
        db_session.execute(
            text("SET CONSTRAINTS ALL IMMEDIATE")
        )

    assert error.value.orig.sqlstate == "23514"


def test_match_with_one_participant(
    db_session,
    match_id,
    workspace_id,
    team_ids,
):
    """Un partido con un único participante es inválido."""

    insert_participant(
        db_session,
        match_id,
        workspace_id,
        team_ids[0],
        "HOME",
        2,
    )

    with pytest.raises(IntegrityError) as error:
        db_session.execute(
            text("SET CONSTRAINTS ALL IMMEDIATE")
        )

    assert error.value.orig.sqlstate == "23514"


def test_same_team_on_both_sides(
    db_session,
    match_id,
    workspace_id,
    team_ids,
):
    """Un equipo no puede enfrentarse a sí mismo."""

    insert_participant(
        db_session,
        match_id,
        workspace_id,
        team_ids[0],
        "HOME",
        2,
    )

    with pytest.raises(IntegrityError) as error:
        insert_participant(
            db_session,
            match_id,
            workspace_id,
            team_ids[0],
            "AWAY",
            1,
        )

    assert error.value.orig.sqlstate == "23505"


def test_duplicate_home_side(
    db_session,
    match_id,
    workspace_id,
    team_ids,
):
    """No pueden existir dos equipos locales."""

    insert_participant(
        db_session,
        match_id,
        workspace_id,
        team_ids[0],
        "HOME",
        2,
    )

    with pytest.raises(IntegrityError) as error:
        insert_participant(
            db_session,
            match_id,
            workspace_id,
            team_ids[1],
            "HOME",
            1,
        )

    assert error.value.orig.sqlstate == "23505"


def test_negative_goals(
    db_session,
    match_id,
    workspace_id,
    team_ids,
):
    """Los goles negativos deben ser rechazados."""

    with pytest.raises(IntegrityError) as error:
        insert_participant(
            db_session,
            match_id,
            workspace_id,
            team_ids[0],
            "HOME",
            -1,
        )

    assert error.value.orig.sqlstate == "23514"


def test_invalid_side(
    db_session,
    match_id,
    workspace_id,
    team_ids,
):
    """La condición debe ser HOME o AWAY."""

    with pytest.raises(IntegrityError) as error:
        insert_participant(
            db_session,
            match_id,
            workspace_id,
            team_ids[0],
            "NONE",
            1,
        )

    assert error.value.orig.sqlstate == "23514"


def test_nonexistent_team(
    db_session,
    match_id,
    workspace_id,
):
    """Un participante debe referenciar un equipo existente."""

    with pytest.raises(IntegrityError) as error:
        insert_participant(
            db_session,
            match_id,
            workspace_id,
            -1,
            "HOME",
            1,
        )

    assert error.value.orig.sqlstate == "23503"


def test_delete_team_with_matches(
    db_session,
    complete_match_id,
    team_ids,
):
    """Un equipo con partidos registrados no debe eliminarse."""

    with pytest.raises(IntegrityError) as error:
        db_session.execute(
            text("""
                DELETE FROM analytics.teams
                WHERE id = :team_id
            """),
            {"team_id": team_ids[0]},
        )

    assert error.value.orig.sqlstate == "23503"
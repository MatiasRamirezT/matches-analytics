from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def create_match_data(session, workspace_id, prefix):
    """Prepara los datos necesarios para registrar un partido."""

    competition_id = session.execute(
        text("""
            INSERT INTO analytics.competitions (
                workspace_id, name
            )
            VALUES (:workspace_id, :name)
            RETURNING id
        """),
        {
            "workspace_id": workspace_id,
            "name": f"{prefix}-Liga",
        },
    ).scalar_one()

    teams = []

    for side in ["Local", "Visitante"]:
        team_id = session.execute(
            text("""
                INSERT INTO analytics.teams (
                    workspace_id, name
                )
                VALUES (:workspace_id, :name)
                RETURNING id
            """),
            {
                "workspace_id": workspace_id,
                "name": f"{prefix}-{side}",
            },
        ).scalar_one()

        teams.append(team_id)

    match_id = session.execute(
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

    return match_id, competition_id, teams


def add_participant(
    session,
    match_id,
    workspace_id,
    team_id,
    side,
    goals,
):
    session.execute(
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


def test_valid_transaction_commit(test_engine, workspace_id):
    """Una transacción válida debe guardar todos sus registros."""

    prefix = uuid4().hex

    with Session(test_engine) as session:
        match_id, competition_id, teams = create_match_data(
            session,
            workspace_id,
            prefix,
        )

        try:
            add_participant(
                session, match_id, workspace_id,
                teams[0], "HOME", 2,
            )

            add_participant(
                session, match_id, workspace_id,
                teams[1], "AWAY", 1,
            )

            session.commit()

            # Comprobar desde una sesión independiente.
            with Session(test_engine) as verification:
                count = verification.execute(
                    text("""
                        SELECT COUNT(*)
                        FROM analytics.match_participants
                        WHERE match_id = :match_id
                    """),
                    {"match_id": match_id},
                ).scalar_one()

                assert count == 2

        finally:
            session.rollback()

            # Limpiar los datos confirmados durante la prueba.
            session.execute(
                text("""
                    DELETE FROM analytics.matches
                    WHERE id = :id
                """),
                {"id": match_id},
            )

            for team_id in teams:
                session.execute(
                    text("""
                        DELETE FROM analytics.teams
                        WHERE id = :id
                    """),
                    {"id": team_id},
                )

            session.execute(
                text("""
                    DELETE FROM analytics.competitions
                    WHERE id = :id
                """),
                {"id": competition_id},
            )

            session.commit()


def test_invalid_transaction_rollback(
    test_engine,
    workspace_id,
):
    """Un partido inválido debe revertirse completamente."""

    prefix = uuid4().hex

    with Session(test_engine) as session:
        match_id, competition_id, teams = create_match_data(
            session,
            workspace_id,
            prefix,
        )

        # Registrar únicamente al participante local.
        add_participant(
            session, match_id, workspace_id,
            teams[0], "HOME", 2,
        )

        # El trigger diferido debe rechazar el COMMIT.
        with pytest.raises(IntegrityError) as error:
            session.commit()

        assert error.value.orig.sqlstate == "23514"

        session.rollback()

    with Session(test_engine) as verification:
        match_exists = verification.execute(
            text("""
                SELECT EXISTS (
                    SELECT 1
                    FROM analytics.matches
                    WHERE id = :id
                )
            """),
            {"id": match_id},
        ).scalar_one()

        team_count = verification.execute(
            text("""
                SELECT COUNT(*)
                FROM analytics.teams
                WHERE id IN (:home_id, :away_id)
            """),
            {
                "home_id": teams[0],
                "away_id": teams[1],
            },
        ).scalar_one()

        competition_exists = verification.execute(
            text("""
                SELECT EXISTS (
                    SELECT 1
                    FROM analytics.competitions
                    WHERE id = :id
                )
            """),
            {"id": competition_id},
        ).scalar_one()

        assert match_exists is False
        assert team_count == 0
        assert competition_exists is False


def test_explicit_rollback(test_engine, workspace_id):
    """Un rollback explícito debe descartar los cambios."""

    prefix = uuid4().hex

    with Session(test_engine) as session:
        match_id, _, teams = create_match_data(
            session,
            workspace_id,
            prefix,
        )

        add_participant(
            session, match_id, workspace_id,
            teams[0], "HOME", 3,
        )

        add_participant(
            session, match_id, workspace_id,
            teams[1], "AWAY", 2,
        )

        session.rollback()

    with Session(test_engine) as verification:
        result = verification.execute(
            text("""
                SELECT COUNT(*)
                FROM analytics.matches
                WHERE id = :id
            """),
            {"id": match_id},
        ).scalar_one()

        assert result == 0
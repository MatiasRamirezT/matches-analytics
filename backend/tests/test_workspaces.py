import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def create_team(session, workspace_id, name):
    return session.execute(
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


def create_competition(session, workspace_id):
    return session.execute(
        text("""
            INSERT INTO analytics.competitions (
                workspace_id,
                name
            )
            VALUES (:workspace_id, 'Liga de pruebas')
            RETURNING id
        """),
        {"workspace_id": workspace_id},
    ).scalar_one()


def create_match(session, workspace_id, competition_id):
    return session.execute(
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


def test_same_team_name_different_workspaces(
    isolated_session,
    workspace_id,
    secondary_workspace_id,
):
    """Dos espacios pueden registrar equipos con el mismo nombre."""

    first_id = create_team(
        isolated_session,
        workspace_id,
        "Real Madrid",
    )

    second_id = create_team(
        isolated_session,
        secondary_workspace_id,
        "Real Madrid",
    )

    assert first_id != second_id


def test_cross_workspace_competition(
    isolated_session,
    workspace_id,
    secondary_workspace_id,
):
    """Un partido no puede usar competiciones de otro espacio."""

    competition_id = create_competition(
        isolated_session,
        secondary_workspace_id,
    )

    with pytest.raises(IntegrityError) as error:
        create_match(
            isolated_session,
            workspace_id,
            competition_id,
        )

    assert error.value.orig.sqlstate == "23503"


def test_cross_workspace_team(
    isolated_session,
    workspace_id,
    secondary_workspace_id,
):
    """Un partido no puede utilizar equipos de otro espacio."""

    competition_id = create_competition(
        isolated_session,
        workspace_id,
    )

    match_id = create_match(
        isolated_session,
        workspace_id,
        competition_id,
    )

    external_team_id = create_team(
        isolated_session,
        secondary_workspace_id,
        "Barcelona",
    )

    with pytest.raises(IntegrityError) as error:
        isolated_session.execute(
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
                    'HOME',
                    2
                )
            """),
            {
                "match_id": match_id,
                "workspace_id": workspace_id,
                "team_id": external_team_id,
            },
        )

    assert error.value.orig.sqlstate == "23503"
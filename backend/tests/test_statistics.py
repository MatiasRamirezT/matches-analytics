from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def insert_stat(
    db_session,
    match_id,
    side,
    stat_code,
    value,
):
    """Registra una estadística de un participante."""

    stat_type_id = db_session.execute(
        text("""
            SELECT id
            FROM analytics.stat_types
            WHERE code = :code
        """),
        {"code": stat_code},
    ).scalar_one()

    db_session.execute(
        text("""
            INSERT INTO analytics.match_stat_values (
                match_id,
                side,
                stat_type_id,
                value
            )
            VALUES (
                :match_id,
                :side,
                :stat_type_id,
                :value
            )
        """),
        {
            "match_id": match_id,
            "side": side,
            "stat_type_id": stat_type_id,
            "value": value,
        },
    )


def test_valid_possession(db_session, complete_match_id):
    """Una posesión decimal válida debe aceptarse."""

    insert_stat(
        db_session,
        complete_match_id,
        "HOME",
        "possession",
        Decimal("65.50"),
    )

    result = db_session.execute(
        text("""
            SELECT value
            FROM analytics.match_stat_values
            WHERE match_id = :match_id
            AND side = 'HOME'
        """),
        {"match_id": complete_match_id},
    ).scalar_one()

    assert result == Decimal("65.50")


@pytest.mark.parametrize("value", [0, 100])
def test_possession_boundaries(
    db_session,
    complete_match_id,
    value,
):
    """Los límites de posesión deben ser válidos."""

    insert_stat(
        db_session,
        complete_match_id,
        "HOME",
        "possession",
        value,
    )

    db_session.execute(
        text("SET CONSTRAINTS ALL IMMEDIATE")
    )


@pytest.mark.parametrize("value", [-1, 101])
def test_invalid_possession(
    db_session,
    complete_match_id,
    value,
):
    """La posesión debe estar entre 0 y 100."""

    with pytest.raises(IntegrityError) as error:
        insert_stat(
            db_session,
            complete_match_id,
            "HOME",
            "possession",
            value,
        )

    assert error.value.orig.sqlstate == "23514"


def test_negative_corners(db_session, complete_match_id):
    """Los córners negativos deben rechazarse."""

    with pytest.raises(IntegrityError) as error:
        insert_stat(
            db_session,
            complete_match_id,
            "HOME",
            "corners",
            -2,
        )

    assert error.value.orig.sqlstate == "23514"


def test_decimal_corners(db_session, complete_match_id):
    """Los córners deben ser valores enteros."""

    with pytest.raises(IntegrityError) as error:
        insert_stat(
            db_session,
            complete_match_id,
            "HOME",
            "corners",
            Decimal("5.50"),
        )

    assert error.value.orig.sqlstate == "23514"


def test_zero_corners(db_session, complete_match_id):
    """Cero es una observación estadística válida."""

    insert_stat(
        db_session,
        complete_match_id,
        "HOME",
        "corners",
        0,
    )

    result = db_session.execute(
        text("""
            SELECT value
            FROM analytics.match_stat_values
            WHERE match_id = :match_id
            AND side = 'HOME'
        """),
        {"match_id": complete_match_id},
    ).scalar_one()

    assert result == 0


def test_duplicate_stat(db_session, complete_match_id):
    """Una estadística no puede registrarse dos veces."""

    insert_stat(
        db_session,
        complete_match_id,
        "HOME",
        "corners",
        5,
    )

    with pytest.raises(IntegrityError) as error:
        insert_stat(
            db_session,
            complete_match_id,
            "HOME",
            "corners",
            6,
        )

    assert error.value.orig.sqlstate == "23505"


def test_valid_shots(db_session, complete_match_id):
    """Los tiros a puerta pueden ser inferiores al total."""

    insert_stat(
        db_session,
        complete_match_id,
        "HOME",
        "total_shots",
        12,
    )

    insert_stat(
        db_session,
        complete_match_id,
        "HOME",
        "shots_on_target",
        5,
    )

    db_session.execute(
        text("SET CONSTRAINTS ALL IMMEDIATE")
    )


def test_invalid_shots(db_session, complete_match_id):
    """Los tiros a puerta no pueden superar el total."""

    insert_stat(
        db_session,
        complete_match_id,
        "HOME",
        "total_shots",
        5,
    )

    insert_stat(
        db_session,
        complete_match_id,
        "HOME",
        "shots_on_target",
        9,
    )

    with pytest.raises(IntegrityError) as error:
        db_session.execute(
            text("SET CONSTRAINTS ALL IMMEDIATE")
        )

    assert error.value.orig.sqlstate == "23514"


def test_missing_statistics(db_session, complete_match_id):
    """Un partido puede tener estadísticas incompletas."""

    insert_stat(
        db_session,
        complete_match_id,
        "HOME",
        "shots_on_target",
        4,
    )

    db_session.execute(
        text("SET CONSTRAINTS ALL IMMEDIATE")
    )

    result = db_session.execute(
        text("""
            SELECT COUNT(*)
            FROM analytics.match_stat_values
            WHERE match_id = :match_id
        """),
        {"match_id": complete_match_id},
    ).scalar_one()

    assert result == 1
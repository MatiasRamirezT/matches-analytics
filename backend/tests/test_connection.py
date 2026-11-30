from sqlalchemy import text


def test_database_connection(db_session):
    result = db_session.execute(
        text("SELECT 1")
    ).scalar_one()

    assert result == 1


def test_database_user(db_session):
    result = db_session.execute(
        text("SELECT current_user")
    ).scalar_one()

    assert result == "matches_app"


def test_database_schema(db_session):
    result = db_session.execute(
        text("""
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.schemata
                WHERE schema_name = 'analytics'
            )
        """)
    ).scalar_one()

    assert result is True


def test_initial_statistics(db_session):
    result = db_session.execute(
        text("""
            SELECT COUNT(*)
            FROM analytics.stat_types
        """)
    ).scalar_one()

    assert result == 7


def test_default_workspace(db_session):
    result = db_session.execute(
        text("""
            SELECT COUNT(*)
            FROM analytics.workspaces
            WHERE name = :name
        """),
        {"name": "Personal"},
    ).scalar_one()

    assert result == 1
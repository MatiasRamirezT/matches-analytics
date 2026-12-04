"""Fase 4: perspectiva de cada participante y alta de métricas."""

from alembic import op

revision = "1d2ac44e719f"
down_revision = "cc2549feee25"
branch_labels = None
depends_on = None


def upgrade():
    # La PK (match_id, side) identifica las dos filas que se emparejan.
    op.execute("""
        CREATE VIEW analytics.team_match_history AS
        SELECT m.workspace_id, m.id AS match_id, m.played_on, p.side,
               p.team_id, opponent.team_id AS opponent_id,
               p.goals AS goals_for, opponent.goals AS goals_against
        FROM analytics.matches m
        JOIN analytics.match_participants p ON p.match_id = m.id
        JOIN analytics.match_participants opponent
          ON opponent.match_id = m.id AND opponent.side <> p.side
    """)
    op.execute("GRANT SELECT ON analytics.team_match_history TO matches_app")
    op.execute("""
        GRANT INSERT (code, name, unit, value_kind, min_value, max_value)
        ON analytics.stat_types TO matches_app
    """)


def downgrade():
    op.execute("""
        REVOKE INSERT (code, name, unit, value_kind, min_value, max_value)
        ON analytics.stat_types FROM matches_app
    """)
    op.execute("DROP VIEW analytics.team_match_history")

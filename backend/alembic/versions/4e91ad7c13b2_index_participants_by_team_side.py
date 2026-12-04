"""Fase 7: consultas de participantes por equipo y condición."""

from alembic import op

revision = "4e91ad7c13b2"
down_revision = "1d2ac44e719f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_match_participants_team_id_side", "match_participants",
                    ["team_id", "side"], schema="analytics")


def downgrade() -> None:
    op.drop_index("ix_match_participants_team_id_side", table_name="match_participants", schema="analytics")

from sqlalchemy import (
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MatchParticipant(Base):
    __tablename__ = "match_participants"

    match_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    side: Mapped[str] = mapped_column(
        String(4),
        primary_key=True,
    )

    workspace_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    team_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    goals: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    __table_args__ = (
        Index("ix_match_participants_team_id_side", "team_id", "side"),
        ForeignKeyConstraint(
            ["workspace_id", "match_id"],
            [
                "analytics.matches.workspace_id",
                "analytics.matches.id",
            ],
            ondelete="CASCADE",
        ),

        ForeignKeyConstraint(
            ["workspace_id", "team_id"],
            [
                "analytics.teams.workspace_id",
                "analytics.teams.id",
            ],
            ondelete="RESTRICT",
        ),

        UniqueConstraint("match_id", "team_id"),

        CheckConstraint(
            "side IN ('HOME', 'AWAY')",
            name="valid_side",
        ),

        CheckConstraint(
            "goals >= 0",
            name="goals_non_negative",
        ),
    )

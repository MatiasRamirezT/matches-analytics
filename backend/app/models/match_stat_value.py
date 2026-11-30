from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MatchStatValue(Base):
    __tablename__ = "match_stat_values"

    match_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    side: Mapped[str] = mapped_column(
        String(4),
        primary_key=True,
    )

    stat_type_id: Mapped[int] = mapped_column(
        ForeignKey(
            "analytics.stat_types.id",
            ondelete="RESTRICT",
        ),
        primary_key=True,
    )

    value: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["match_id", "side"],
            [
                "analytics.match_participants.match_id",
                "analytics.match_participants.side",
            ],
            ondelete="CASCADE",
        ),

        CheckConstraint(
            "value >= 0",
            name="value_non_negative",
        ),
    )
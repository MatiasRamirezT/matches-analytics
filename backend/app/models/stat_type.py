from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Identity,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class StatType(Base):
    __tablename__ = "stat_types"

    id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True,
    )

    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    unit: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    value_kind: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    min_value: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    max_value: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true(),
    )

    __table_args__ = (
        UniqueConstraint("code"),

        CheckConstraint(
            "value_kind IN ('INTEGER', 'DECIMAL')",
            name="valid_value_kind",
        ),

        CheckConstraint(
            "min_value >= 0",
            name="min_value_non_negative",
        ),

        CheckConstraint(
            "max_value IS NULL OR max_value >= min_value",
            name="valid_value_range",
        ),
    )
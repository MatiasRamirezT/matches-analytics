from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Integer,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True,
    )

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("analytics.workspaces.id", ondelete="RESTRICT"),
        nullable=False,
    )

    competition_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    played_on: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    __table_args__ = (
        UniqueConstraint("workspace_id", "id"),

        ForeignKeyConstraint(
            ["workspace_id", "competition_id"],
            [
                "analytics.competitions.workspace_id",
                "analytics.competitions.id",
            ],
            ondelete="RESTRICT",
        ),
    )
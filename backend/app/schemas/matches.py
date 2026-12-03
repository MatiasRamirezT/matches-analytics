from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


Identifier = Annotated[int, Field(strict=True, gt=0, le=2147483647)]
Goals = Annotated[int, Field(strict=True, ge=0, le=2147483647)]
StatValue = Annotated[Decimal, Field(ge=0, lt=10**10, decimal_places=2, allow_inf_nan=False)]


class SideInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    team_id: Identifier
    goals: Goals
    statistics: dict[str, StatValue] = Field(default_factory=dict)


class MatchInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    played_on: date
    competition_id: Identifier
    home: SideInput
    away: SideInput

    @model_validator(mode="after")
    def distinct_teams(self) -> Self:
        if self.home.team_id == self.away.team_id:
            raise ValueError("El local y el visitante deben ser equipos distintos.")
        return self


class SideRead(SideInput):
    team_name: str


class MatchRead(BaseModel):
    id: int
    workspace_id: int
    played_on: date
    competition_id: int
    competition_name: str
    updated_at: datetime
    home: SideRead
    away: SideRead


class StatRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    name: str
    unit: str
    value_kind: Literal["INTEGER", "DECIMAL"]
    min_value: Decimal
    max_value: Decimal | None
    is_active: bool

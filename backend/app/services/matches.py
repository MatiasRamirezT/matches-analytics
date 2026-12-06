from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import and_, delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.competition import Competition
from app.models.match import Match
from app.models.match_participant import MatchParticipant as Participant
from app.models.match_stat_value import MatchStatValue as Stat
from app.models.stat_type import StatType
from app.models.team import Team
from app.schemas.matches import MatchInput, MatchRead, SideInput


def read_matches(db: Session, workspace_id: int, match_id: int | None = None) -> list[MatchRead]:
    # Un solo SELECT mantiene marcador y estadísticas en la misma instantánea.
    query = (
        select(Match, Competition.name, Participant, Team.name, StatType.code, Stat.value)
        .select_from(Match)
        .join(Competition, Competition.id == Match.competition_id)
        .join(Participant, Participant.match_id == Match.id)
        .join(Team, Team.id == Participant.team_id)
        .outerjoin(Stat, and_(Stat.match_id == Participant.match_id, Stat.side == Participant.side))
        .outerjoin(StatType, StatType.id == Stat.stat_type_id)
        .where(Match.workspace_id == workspace_id)
        .order_by(Match.played_on.desc(), Match.id.desc())
    )
    if match_id is not None:
        query = query.where(Match.id == match_id)
    matches: dict[int, dict] = {}
    for match, competition, part, team, code, value in db.execute(query):
        if match.id not in matches:
            matches[match.id] = dict(id=match.id, workspace_id=workspace_id, played_on=match.played_on,
                                     competition_id=match.competition_id, competition_name=competition,
                                     updated_at=match.updated_at)
        side = matches[match.id].setdefault(part.side.lower(), dict(team_id=part.team_id,
                                             team_name=team, goals=part.goals, statistics={}))
        if code is not None:
            side["statistics"][code] = value
    return [MatchRead.model_validate(item) for item in matches.values()]


def lock_match(db: Session, workspace_id: int, match_id: int, expected: datetime | None) -> Match:
    match = db.scalar(select(Match).where(Match.workspace_id == workspace_id,
                                          Match.id == match_id).with_for_update())
    if match is None:
        raise HTTPException(404, "Partido no encontrado en este espacio.")
    if expected is not None and expected != match.updated_at:
        raise HTTPException(409, "El partido cambió. Abre la versión actual antes de continuar.")
    return match


def validate_stats(side: SideInput, types: dict[str, StatType]) -> None:
    for code, value in side.statistics.items():
        stat = types.get(code)
        if stat is None or not stat.is_active:
            raise HTTPException(422, f"Estadística desconocida o inactiva: {code}.")
        if stat.value_kind == "INTEGER" and value != value.to_integral_value():
            raise HTTPException(422, f"{stat.name} requiere un entero.")
        if value < stat.min_value or (stat.max_value is not None and value > stat.max_value):
            raise HTTPException(422, f"{stat.name} está fuera del rango permitido.")
    shots = side.statistics.get("shots_on_target")
    total = side.statistics.get("total_shots")
    if shots is not None and total is not None and shots > total:
        raise HTTPException(422, "Los tiros a puerta superan los tiros totales.")


def save_match(db: Session, workspace_id: int, body: MatchInput, match: Match | None = None) -> MatchRead:
    competition = db.scalar(select(Competition.id).where(Competition.workspace_id == workspace_id,
                                                         Competition.id == body.competition_id))
    # Serializar altas y ediciones de la misma pareja antes de buscar el partido.
    # El orden de bloqueo es el mismo al intercambiar local y visitante.
    team_ids = db.scalars(
        select(Team.id)
        .where(Team.workspace_id == workspace_id, Team.id.in_([body.home.team_id, body.away.team_id]))
        .order_by(Team.id)
        .with_for_update(key_share=True)
    ).all()
    if competition is None or len(team_ids) != 2:
        raise HTTPException(422, "La competición y los dos equipos deben pertenecer al espacio seleccionado.")
    duplicate = (
        select(Match.id)
        .join(Participant, Participant.match_id == Match.id)
        .where(Match.workspace_id == workspace_id, Match.played_on == body.played_on,
               Participant.team_id.in_(team_ids))
        .group_by(Match.id)
        .having(func.count() == 2)
    )
    if match is not None:
        duplicate = duplicate.where(Match.id != match.id)
    duplicate_id = db.scalar(duplicate.order_by(Match.id).limit(1))
    if duplicate_id is not None:
        raise HTTPException(409, f"Ya existe el partido #{duplicate_id} entre estos equipos en esa fecha.")
    types = {stat.code: stat for stat in db.scalars(select(StatType))}
    sides = {"HOME": body.home, "AWAY": body.away}
    for side in sides.values():
        validate_stats(side, types)
    try:
        if match is None:
            match = Match(workspace_id=workspace_id)
            db.add(match)
        match.competition_id = body.competition_id
        match.played_on = body.played_on
        match.updated_at = datetime.now(timezone.utc)
        db.flush()
        # Borrar primero los participantes sustituidos permite intercambiar local y visitante.
        participants = {p.side: p for p in db.scalars(select(Participant).where(Participant.match_id == match.id))}
        for key, part in list(participants.items()):
            if part.team_id != sides[key].team_id:
                db.delete(part)
                del participants[key]
        db.flush()
        db.execute(delete(Stat).where(Stat.match_id == match.id,
                                      Stat.stat_type_id.in_([s.id for s in types.values() if s.is_active])))
        for key, side in sides.items():
            part = participants.get(key)
            if part is None:
                part = Participant(match_id=match.id, workspace_id=workspace_id, side=key, team_id=side.team_id)
                db.add(part)
            part.goals = side.goals
        db.flush()
        for key, side in sides.items():
            db.add_all(Stat(match_id=match.id, side=key, stat_type_id=types[code].id, value=value)
                       for code, value in side.statistics.items())
        db.flush()
        result, = read_matches(db, workspace_id, match.id)
        db.commit()
        return result
    except IntegrityError as exc:
        db.rollback()
        state = getattr(exc.orig, "sqlstate", None)
        if state == "23503":
            raise HTTPException(409, "Un registro relacionado cambió. Actualiza los catálogos.") from exc
        if state in {"23505", "23514"}:
            raise HTTPException(422, "Los participantes o las estadísticas incumplen las reglas del partido.") from exc
        raise

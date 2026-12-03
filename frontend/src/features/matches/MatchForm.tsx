import { useState } from 'react'
import type { SubmitEvent } from 'react'
import type { CatalogItem } from '../../api/catalogs'
import type { Match, MatchInput, Side, StatType } from '../../api/matches'

const sides: Side[] = ['home', 'away']
const label = { home: 'Local', away: 'Visitante' }

type Props = {
  teams: CatalogItem[]; competitions: CatalogItem[]; types: StatType[]; previous?: Match
  busy: boolean; onSave: (input: MatchInput) => void; onCancel: () => void
}

export default function MatchForm({ teams, competitions, types, previous, busy, onSave, onCancel }: Props) {
  const [error, setError] = useState('')
  const active = types.filter(stat => stat.is_active)
  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    function participant(side: Side) {
      const statistics: Record<string, string> = {}
      for (const stat of active) {
        const raw = String(data.get(side + '.' + stat.code) ?? '').trim()
        if (raw !== '') statistics[stat.code] = raw
      }
      return { team_id: Number(data.get(side + '-team')), goals: Number(data.get(side + '-goals')), statistics }
    }
    const home = participant('home')
    const away = participant('away')
    if (home.team_id === away.team_id) { setError('Selecciona dos equipos distintos.'); return }
    for (const { statistics } of [home, away]) {
      if (statistics.shots_on_target !== undefined && statistics.total_shots !== undefined &&
          Number(statistics.shots_on_target) > Number(statistics.total_shots)) {
        setError('Los tiros a puerta superan los tiros totales.'); return
      }
    }
    setError('')
    onSave({ played_on: String(data.get('played_on')), competition_id: Number(data.get('competition_id')), home, away })
  }

  return <form className="panel match-form" onSubmit={submit}>
    <h2>{previous ? 'Editar partido' : 'Registrar partido'}</h2>
    <fieldset disabled={busy}>
      <div className="match-columns">
        <label>Fecha<input type="date" name="played_on" required defaultValue={previous?.played_on} /></label>
        <label>Competición<select required name="competition_id" defaultValue={previous?.competition_id ?? ''}>
          <option value="">Seleccionar competición</option>
          {competitions.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select></label>
      </div>
      <div className="match-columns">
        {sides.map(side => <fieldset key={side} className="match-side">
          <legend>{label[side]}</legend>
          <label>Equipo {label[side].toLowerCase()}<select required name={side + '-team'} defaultValue={previous?.[side].team_id ?? ''}>
            <option value="">Seleccionar equipo</option>
            {teams.map(team => <option key={team.id} value={team.id}>{team.name}</option>)}
          </select></label>
          <label>Goles {label[side].toLowerCase()}<input required type="number" min="0" max="2147483647" step="1"
            name={side + '-goals'} defaultValue={previous?.[side].goals} /></label>
        </fieldset>)}
      </div>
      {!!active.length && <details className="match-stats">
        <summary>Estadísticas opcionales</summary>
        <p>Deja el campo vacío si desconoces el dato. Escribe 0 si registraste cero.</p>
        {active.map(stat => <fieldset key={stat.code}>
          <legend>{stat.name}{stat.unit === 'percent' ? ' (%)' : ''}</legend>
          <div className="match-columns">{sides.map(side => <label key={side}>{label[side]}
            <input type="number" aria-label={stat.name + ' · ' + label[side]} name={side + '.' + stat.code}
              min={stat.min_value} max={stat.max_value ?? '9999999999.99'} step={stat.value_kind === 'INTEGER' ? '1' : '0.01'}
              defaultValue={previous?.[side].statistics[stat.code] ?? ''} />
          </label>)}</div>
        </fieldset>)}
      </details>}
      {error && <p role="alert">{error}</p>}
      <div className="actions"><button className="primary">{previous ? 'Guardar cambios' : 'Guardar partido'}</button>
        {previous && <button type="button" onClick={onCancel}>Cancelar edición</button>}
      </div>
    </fieldset>
  </form>
}

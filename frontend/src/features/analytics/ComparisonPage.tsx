import { lazy, Suspense, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { fetchWorkspaces } from '../../api/workspaces'
import { catalogUrl, listCatalog } from '../../api/catalogs'
import type { CatalogItem } from '../../api/catalogs'
import TeamLogo from '../catalogs/TeamLogo'
import { fetchComparison, fetchEncounters } from '../../api/analytics'
import type { Metric, SideFilter } from '../../api/analytics'
import './comparison.css'
import { strongestTrends } from './trends'

const number = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 2 })
const AverageCharts = lazy(() => import('./ComparisonCharts').then(module => ({ default: module.AverageCharts })))
const EncounterChart = lazy(() => import('./ComparisonCharts').then(module => ({ default: module.EncounterChart })))

const sideLabel = { HOME: 'local', AWAY: 'visitante', ALL: 'general' }

function Average({ metric, other }: { metric: Metric; other: Metric }) {
  if (metric.average === null) return <>Sin dato</>
  const n = metric.sample_size
  const warning = n < 5 ? ' · muy pequeña' : n < 10 ? ' · limitada' : ''
  const scale = metric.unit === 'percent' ? 100 : Math.max(metric.average, other.average ?? 0)
  return <>{number.format(metric.average)}{metric.unit === 'percent' && ' %'}
    <span className="average-track" aria-hidden="true"><span style={{ width: `${scale ? metric.average / scale * 100 : 0}%` }} /></span>
    <small>{n} {n === 1 ? 'partido' : 'partidos'}{warning}</small></>
}

export default function ComparisonPage() {
  const spaces = useQuery({ queryKey: ['workspaces'], queryFn: ({ signal }) => fetchWorkspaces(signal) })
  const [selected, setSelected] = useState(0)
  if (spaces.isError) return <p role="alert">No se pudieron cargar los espacios. <button onClick={() => void spaces.refetch()}>Reintentar</button></p>
  if (!spaces.data) return <p role="status">Cargando espacios.</p>
  const active = spaces.data.find(item => item.id === selected) ?? spaces.data[0]
  if (!active) return <p className="panel">Todavía no hay espacios de trabajo.</p>
  return <div className="catalog-manager comparison">
    {spaces.data.length > 1 && <label className="workspace-select">Espacio de trabajo<select value={active.id} onChange={e => setSelected(Number(e.target.value))}>
      {spaces.data.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>}
    <Compare key={active.id} workspace={active.id} /></div>
}

type PickerProps = {
  roleName: 'Local' | 'Visitante'
  teams: CatalogItem[]
  selected?: CatalogItem
  opponent?: CatalogItem
  onSelect: (id: number) => void
}

function TeamPicker({ roleName, teams, selected, opponent, onSelect }: PickerProps) {
  return <label className="team-card">
    <span className="team-role">{roleName}</span>
    <span className="team-symbol" aria-hidden="true">
      {selected?.logo_path ? <TeamLogo key={selected.logo_path}
        url={catalogUrl('teams', selected.workspace_id, '/' + selected.id + '/logo') + '&v=' + encodeURIComponent(selected.logo_path)} />
        : selected ? selected.name.slice(0, 1).toUpperCase() : <span className="add-team" />}
    </span>
    <span className="team-choice">{selected?.name ?? 'Elegir equipo'}</span>
    <select aria-label={'Equipo ' + roleName.toLowerCase()} value={selected?.id ?? ''} disabled={!teams.length}
      onChange={event => onSelect(Number(event.target.value))}>
      <option value="">{selected ? 'Quitar selección' : 'Elegir equipo'}</option>
      {teams.map(team => <option key={team.id} value={team.id} disabled={team.id === opponent?.id}>{team.name}</option>)}
    </select>
  </label>
}

function Compare({ workspace }: { workspace: number }) {
  const teams = useQuery({ queryKey: ['teams', workspace], queryFn: ({ signal }) => listCatalog('teams', workspace, signal) })
  const [firstId, setFirst] = useState(0)
  const [secondId, setSecond] = useState(0)
  const [firstSide, setFirstSide] = useState<SideFilter>('HOME')
  const [secondSide, setSecondSide] = useState<SideFilter>('AWAY')
  const [lastN, setLastN] = useState('')
  const [chartView, setChartView] = useState<'bars' | 'radar'>('bars')
  const [metricCode, setMetricCode] = useState('')
  const items = teams.data ?? []
  const first = items.find(t => t.id === firstId)
  const second = items.find(t => t.id === secondId && t.id !== first?.id)
  const result = useQuery({
    queryKey: ['comparison', workspace, first?.id, second?.id, firstSide, secondSide, lastN], enabled: !!first && !!second,
    queryFn: ({ signal }) => fetchComparison(workspace, first!.id, second!.id, firstSide, secondSide, lastN, signal),
  })
  const history = useQuery({
    queryKey: ['head-to-head', workspace, first?.id, second?.id], enabled: !!first && !!second,
    queryFn: ({ signal }) => fetchEncounters(workspace, first!.id, second!.id, signal),
  })
  const trends = strongestTrends(result.data?.coincidences ?? [])
  if (teams.isError) return <p role="alert">No se pudieron cargar los equipos. <button onClick={() => void teams.refetch()}>Reintentar</button></p>
  if (!teams.data) return <p role="status">Cargando equipos.</p>
  return <>
    <section className="match-board" aria-label="Seleccionar equipos">
      <TeamPicker roleName="Local" teams={items} selected={first} opponent={second} onSelect={setFirst} />
      <TeamPicker roleName="Visitante" teams={items} selected={second} opponent={first} onSelect={setSecond} />
    </section>
    {items.length < 2 && <p role="status">Se necesitan dos equipos en este espacio para comparar.</p>}
    {first && second && <>
    <section className="panel filters"><h2>Filtros de comparación</h2>
      <div className="match-columns">{[first, second].map((team, i) => <div key={team.id}>
        <label>Condición de {team.name}<select value={i === 0 ? firstSide : secondSide}
          onChange={e => (i === 0 ? setFirstSide : setSecondSide)(e.target.value as SideFilter)}>
          <option value="HOME">Local</option><option value="AWAY">Visitante</option><option value="ALL">General</option></select></label>
      </div>)}</div>
      <label className="workspace-select">Partidos por equipo<select value={lastN} onChange={e => setLastN(e.target.value)}>
        <option value="">Todo el historial</option>{[1, 3, 5, 10, 20].map(n => <option key={n} value={n}>Últimos {n}</option>)}</select></label>
    </section>
    <section className="panel"><h2>Promedios por partido</h2>
      {result.isError ? <p role="alert">No se pudieron cargar los promedios. <button onClick={() => void result.refetch()}>Reintentar</button></p>
      : !result.data ? <p role="status">Calculando promedios.</p> : <>
        <Suspense fallback={<p role="status">Cargando gráfico.</p>}>
          <AverageCharts comparison={result.data} firstName={first.name} secondName={second.name}
            view={chartView} setView={setChartView} code={metricCode} setCode={setMetricCode} />
        </Suspense>
        <div className="table-scroll"><table><thead><tr><th>Métrica</th><th>{first.name}</th><th>{second.name}</th></tr></thead>
          <tbody>{result.data.first.map((metric, i) => <tr key={metric.code}><th scope="row">{metric.name}</th>
            <td><Average metric={metric} other={result.data.second[i]} /></td><td><Average metric={result.data.second[i]} other={metric} /></td></tr>)}</tbody></table></div>
        <h3>Coincidencias por línea</h3>
        <p className="hint">Tendencias históricas con al menos 3 partidos medidos por equipo y un 50 % de cumplimiento en ambos. Se prioriza el porcentaje más bajo de cada pareja.</p>
        {trends.length === 0 ? <p>Sin tendencia compartida con muestra suficiente para estos filtros.</p> :
          <div className="table-scroll"><table><thead><tr><th>Línea</th><th>{first.name} · {sideLabel[firstSide]}</th><th>{second.name} · {sideLabel[secondSide]}</th></tr></thead>
            <tbody>{trends.map(line => {
              return <tr key={`${line.code}-${line.direction}-${line.threshold}`}><th scope="row">{line.name} · {line.direction === 'over' ? 'más de' : 'menos de'} {number.format(line.threshold)}{line.unit === 'percent' && ' %'}</th>
                <td>{line.first_sample ? `${line.first_hits} de ${line.first_sample}` : 'Sin dato'}</td>
                <td>{line.second_sample ? `${line.second_hits} de ${line.second_sample}` : 'Sin dato'}</td></tr>
            })}</tbody></table></div>}
      </>}
    </section>
    <section className="panel"><h2>Enfrentamientos directos</h2><p className="hint">Todos los cruces entre estos equipos, con el local primero.</p>
      {history.isError ? <p role="alert">No se pudo cargar el historial. <button onClick={() => void history.refetch()}>Reintentar</button></p>
        : !history.data ? <p role="status">Cargando historial.</p> : !history.data.length ? <p>Sin enfrentamientos directos registrados.</p>
        : <><Suspense fallback={<p role="status">Cargando gráfico.</p>}>
          <EncounterChart matches={history.data} firstName={first.name} secondName={second.name} />
        </Suspense>
        <ul>{history.data.map(h => <li key={h.match_id} className="record"><time>{h.played_on}</time>
          <strong>{h.first_side === 'HOME' ? first.name : second.name} {h.first_side === 'HOME' ? h.first_goals : h.second_goals}
            {' – '}{h.first_side === 'HOME' ? h.second_goals : h.first_goals} {h.first_side === 'HOME' ? second.name : first.name}</strong></li>)}</ul></>}
    </section>
    </>}
  </>
}

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { fetchWorkspaces } from '../../api/workspaces'
import { listCatalog } from '../../api/catalogs'
import { fetchComparison, fetchEncounters } from '../../api/analytics'
import type { Metric, SideFilter } from '../../api/analytics'
import './comparison.css'

const number = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 2 })

function Average({ metric }: { metric: Metric }) {
  if (metric.average === null) return <>Sin dato</>
  const n = metric.sample_size
  const warning = n < 5 ? ' · muy pequeña' : n < 10 ? ' · limitada' : ''
  return <>{number.format(metric.average)}{metric.unit === 'percent' && ' %'}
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
    <label className="workspace-select">Espacio de trabajo<select value={active.id} onChange={e => setSelected(Number(e.target.value))}>
      {spaces.data.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
    <Compare key={active.id} workspace={active.id} /></div>
}

function Compare({ workspace }: { workspace: number }) {
  const teams = useQuery({ queryKey: ['teams', workspace], queryFn: ({ signal }) => listCatalog('teams', workspace, signal) })
  const [firstId, setFirst] = useState(0)
  const [secondId, setSecond] = useState(0)
  const [firstSide, setFirstSide] = useState<SideFilter>('HOME')
  const [secondSide, setSecondSide] = useState<SideFilter>('AWAY')
  const [lastN, setLastN] = useState('')
  const items = teams.data ?? []
  const first = items.find(t => t.id === firstId) ?? items[0]
  const second = items.find(t => t.id === secondId && t.id !== first?.id) ?? items.find(t => t.id !== first?.id)
  const result = useQuery({
    queryKey: ['comparison', workspace, first?.id, second?.id, firstSide, secondSide, lastN], enabled: !!first && !!second,
    queryFn: ({ signal }) => fetchComparison(workspace, first!.id, second!.id, firstSide, secondSide, lastN, signal),
  })
  const history = useQuery({
    queryKey: ['head-to-head', workspace, first?.id, second?.id], enabled: !!first && !!second,
    queryFn: ({ signal }) => fetchEncounters(workspace, first!.id, second!.id, signal),
  })
  if (teams.isError) return <p role="alert">No se pudieron cargar los equipos. <button onClick={() => void teams.refetch()}>Reintentar</button></p>
  if (!teams.data) return <p role="status">Cargando equipos.</p>
  if (!first || !second) return <p className="panel">Se necesitan dos equipos en este espacio para comparar.</p>
  const a = first, b = second
  function selectTeam(position: number, id: number) {
    if (position === 0) { setFirst(id); setSecond(id === b.id ? a.id : b.id) }
    else { setSecond(id); setFirst(id === a.id ? b.id : a.id) }
  }
  return <>
    <section className="panel filters"><h2>Seleccionar equipos</h2>
      <div className="match-columns">{[first, second].map((team, i) => <div key={i}>
        <label>Equipo {i === 0 ? 'A' : 'B'}<select value={team.id} onChange={e => selectTeam(i, Number(e.target.value))}>
          {items.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}</select></label>
        <label>Condición {i === 0 ? 'A' : 'B'}<select value={i === 0 ? firstSide : secondSide}
          onChange={e => (i === 0 ? setFirstSide : setSecondSide)(e.target.value as SideFilter)}>
          <option value="HOME">Local</option><option value="AWAY">Visitante</option><option value="ALL">General</option></select></label>
      </div>)}</div>
      <label className="workspace-select">Partidos por equipo<select value={lastN} onChange={e => setLastN(e.target.value)}>
        <option value="">Todo el historial</option>{[1, 3, 5, 10, 20].map(n => <option key={n} value={n}>Últimos {n}</option>)}</select></label>
    </section>
    <section className="panel"><h2>Promedios por partido</h2>
      {result.isError ? <p role="alert">No se pudieron cargar los promedios. <button onClick={() => void result.refetch()}>Reintentar</button></p>
      : !result.data ? <p role="status">Calculando promedios.</p> : <>
        <div className="table-scroll"><table><thead><tr><th>Métrica</th><th>{first.name}</th><th>{second.name}</th></tr></thead>
          <tbody>{result.data.first.map((metric, i) => <tr key={metric.code}><th scope="row">{metric.name}</th>
            <td><Average metric={metric} /></td><td><Average metric={result.data.second[i]} /></td></tr>)}</tbody></table></div>
        <h3>Coincidencias de promedios</h3>
        <p>{result.data.first.filter(m => result.data.coincidences.includes(m.code)).map(m => m.name).join(', ') || 'Sin coincidencias.'}</p>
        <p className="hint">Se comparan los promedios con datos en ambos equipos, redondeados a dos decimales.</p>
      </>}
    </section>
    <section className="panel"><h2>Enfrentamientos directos</h2><p className="hint">Todos los cruces entre estos equipos, con el local primero.</p>
      {history.isError ? <p role="alert">No se pudo cargar el historial. <button onClick={() => void history.refetch()}>Reintentar</button></p>
        : !history.data ? <p role="status">Cargando historial.</p> : !history.data.length ? <p>Sin enfrentamientos directos registrados.</p>
        : <ul>{history.data.map(h => <li key={h.match_id} className="record"><time>{h.played_on}</time>
          <strong>{h.first_side === 'HOME' ? first.name : second.name} {h.first_side === 'HOME' ? h.first_goals : h.second_goals}
            {' – '}{h.first_side === 'HOME' ? h.second_goals : h.first_goals} {h.first_side === 'HOME' ? second.name : first.name}</strong></li>)}</ul>}
    </section>
  </>
}

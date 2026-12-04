import { OwnerContext } from '../../api/owner'
import NewMetric from './NewMetric'
import { useContext, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { listCatalog } from '../../api/catalogs'
import { fetchMatches, fetchTypes, removeMatch, saveMatch } from '../../api/matches'
import type { Match, MatchInput } from '../../api/matches'
import { fetchWorkspaces } from '../../api/workspaces'
import MatchForm from './MatchForm'
import '../catalogs/catalog.css'
import './matches.css'

export default function MatchPage() {
  const spaces = useQuery({ queryKey: ['workspaces'], queryFn: ({ signal }) => fetchWorkspaces(signal) })
  const [selection, setSelection] = useState<number>()
  if (!spaces.data) {
    if (spaces.isError) return <div className="panel notice" role="alert">No se pudieron cargar los espacios. <button onClick={() => void spaces.refetch()}>Reintentar</button></div>
    return <p role="status">{spaces.isPaused ? 'Esperando conexión.' : 'Cargando espacios.'}</p>
  }
  const workspace = spaces.data.find(item => item.id === selection) ?? spaces.data[0]
  if (!workspace) return <p className="panel">Todavía no hay espacios de trabajo.</p>
  return <div className="catalog-manager">
    <label className="workspace-select">Espacio de trabajo<select value={workspace.id} onChange={e => setSelection(Number(e.target.value))}>
      {spaces.data.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
    </select></label>
    <WorkspaceMatches key={workspace.id} workspace={workspace.id} />
  </div>
}

type Change = { action: 'save'; body: MatchInput; previous?: Match } | { action: 'remove'; match: Match }

function WorkspaceMatches({ workspace }: { workspace: number }) {
  const owner = useContext(OwnerContext)
  const cache = useQueryClient()
  const teams = useQuery({ queryKey: ['teams', workspace], queryFn: ({ signal }) => listCatalog('teams', workspace, signal) })
  const competitions = useQuery({ queryKey: ['competitions', workspace], queryFn: ({ signal }) => listCatalog('competitions', workspace, signal) })
  const stats = useQuery({ queryKey: ['stat-types'], queryFn: ({ signal }) => fetchTypes(signal) })
  const key = ['matches', workspace]
  const matches = useQuery({ queryKey: key, queryFn: ({ signal }) => fetchMatches(workspace, signal) })
  const [editing, setEditing] = useState<Match>()
  const [removing, setRemoving] = useState<Match>()
  const [revision, setRevision] = useState(0)
  const [notice, setNotice] = useState('')
  const change = useMutation({
    mutationFn: (task: Change) => task.action === 'remove' ? removeMatch(workspace, task.match) : saveMatch(workspace, task.body, task.previous),
    onMutate: () => setNotice(''),
    onSuccess: async (_, task) => {
      setEditing(undefined); setRemoving(undefined); setRevision(i => i + 1)
      setNotice(task.action === 'remove' ? 'Partido eliminado.' : 'Partido guardado.')
      await Promise.all([key, ['comparison'], ['head-to-head']].map(queryKey => cache.invalidateQueries({ queryKey })))
    },
    onError: () => { void cache.invalidateQueries({ queryKey: key }) },
  })
  const queries = [teams, competitions, stats, matches]
  if (queries.some(q => q.isError && !q.data)) return <div className="panel notice" role="alert">No se pudieron cargar los partidos o sus catálogos.
    <button onClick={() => queries.filter(q => q.isError).forEach(q => void q.refetch())}>Reintentar</button></div>
  if (!teams.data || !competitions.data || !stats.data || !matches.data) return <p role="status">{queries.some(q => q.isPaused) ? 'Esperando conexión.' : 'Cargando partidos…'}</p>
  const types = stats.data
  return <>
    {owner && <NewMetric />}
    {owner && (teams.data.length < 2 || !competitions.data.length ? <div className="panel">
      Para registrar un partido necesitas al menos <Link to="/equipos">dos equipos</Link> y <Link to="/competiciones">una competición</Link> en este espacio.
    </div> : <MatchForm key={editing ? editing.id + ':' + editing.updated_at : 'new-' + revision}
      teams={teams.data} competitions={competitions.data} types={types} previous={editing}
      busy={change.isPending} onSave={body => change.mutate({ action: 'save', body, previous: editing })}
      onCancel={() => { setEditing(undefined); change.reset() }} />)}
    {change.isError && <p className="feedback" role="alert">{change.error.message}</p>}
    {notice && <p className="feedback" role="status">{notice}</p>}
    <section className="panel"><h2>Partidos registrados</h2>
      {matches.data.length === 0 && <p>Todavía no hay partidos en este espacio.</p>}
      <ul>{matches.data.map(match => <li className="record" key={match.id}>
        <div><time dateTime={match.played_on}>{match.played_on}</time> · {match.competition_name}
          <p><strong>{match.home.team_name} {match.home.goals} – {match.away.goals} {match.away.team_name}</strong></p>
        </div>
        {owner && <div className="actions"><button disabled={change.isPending} onClick={() => {
          setEditing(match); setRemoving(undefined); change.reset(); setNotice('')
          document.querySelector('.match-form')?.scrollIntoView?.({ block: 'start' })
        }}>Editar</button><button disabled={change.isPending} onClick={() => { setRemoving(match); change.reset(); setNotice('') }}>Eliminar</button></div>}
        {owner && removing?.id === match.id && <div className="confirm">
          <p>¿Eliminar este partido y sus estadísticas?</p>
          <button type="button" disabled={change.isPending} onClick={() => change.mutate({ action: 'remove', match: removing })}>Confirmar eliminación</button>
          <button type="button" disabled={change.isPending} onClick={() => setRemoving(undefined)}>Cancelar</button>
        </div>}
        <details className="match-detail"><summary>Ver estadísticas</summary>
          <table><thead><tr><th>Métrica</th><th>Local</th><th>Visitante</th></tr></thead>
            <tbody>{types.filter(t => t.is_active || t.code in match.home.statistics || t.code in match.away.statistics).map(t =>
              <tr key={t.code}><th>{t.name}</th><td>{match.home.statistics[t.code] ?? 'Sin dato'}</td><td>{match.away.statistics[t.code] ?? 'Sin dato'}</td></tr>
            )}</tbody></table>
        </details>
      </li>)}</ul>
    </section>
  </>
}

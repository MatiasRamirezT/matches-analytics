// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { OwnerContext } from '../../api/owner'
import { afterEach, expect, it, vi } from 'vitest'
import MatchPage from './MatchPage'
import type { Match, MatchInput } from '../../api/matches'

function openPage(teamCount = 2) {
  let rows: Match[] = []
  const teams = [{ id: 1, workspace_id: 4, name: 'Norte' }, { id: 2, workspace_id: 4, name: 'Sur' }].slice(0, teamCount)
  const request = vi.fn(async (path: string, init?: RequestInit) => {
    const url = new URL(path, 'http://localhost')
    const resource = url.pathname.replace('/api/v1/', '')
    if (resource === 'workspaces') return Response.json([{ id: 4, name: 'Personal', created_at: '2026-11-01T00:00:00Z' }])
    if (resource === 'teams') return Response.json(teams)
    if (resource === 'competitions') return Response.json([{ id: 9, workspace_id: 4, name: 'Copa' }])
    if (resource === 'stat-types') return Response.json([{ code: 'corners', name: 'Córners', unit: 'count', value_kind: 'INTEGER', min_value: '0', max_value: null, is_active: true }])
    if (url.searchParams.get('workspace_id') !== '4') throw Error('Falta el espacio')
    if (!init?.method) return Response.json(rows)
    if (init.method === 'DELETE') { rows = []; return new Response(null, { status: 204 }) }
    const body: MatchInput = JSON.parse(String(init.body))
    rows = [{ ...body, id: 7, updated_at: '2026-12-01T01:00:00Z', competition_name: 'Copa',
      home: { ...body.home, team_name: 'Norte' }, away: { ...body.away, team_name: 'Sur' } }]
    return Response.json(rows[0])
  })
  vi.stubGlobal('fetch', request)
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(<MemoryRouter><QueryClientProvider client={client}><OwnerContext.Provider value><MatchPage /></OwnerContext.Provider></QueryClientProvider></MemoryRouter>)
  return request
}

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

function fill(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
}

it('guarda cero, omite el dato desconocido y usa la versión leída al editar y borrar', async () => {
  const request = openPage()
  await screen.findByLabelText('Fecha')
  fill('Fecha', '2026-11-28'); fill('Competición', '9')
  fill('Equipo local', '1'); fill('Equipo visitante', '1')
  fill('Goles local', '0'); fill('Goles visitante', '1')
  fireEvent.click(screen.getByRole('button', { name: 'Guardar partido' }))
  expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'Selecciona dos equipos distintos.')
  fill('Equipo visitante', '2')
  fireEvent.click(screen.getByText('Estadísticas opcionales'))
  fill('Córners · Local', '0')
  fireEvent.click(screen.getByRole('button', { name: 'Guardar partido' }))
  await screen.findByText('Norte 0 – 1 Sur')
  const sent = request.mock.calls.find(([, options]) => options?.method === 'POST')
  expect(JSON.parse(String(sent?.[1]?.body))).toMatchObject({
    home: { goals: 0, statistics: { corners: '0' } }, away: { goals: 1, statistics: {} },
  })
  const edit = screen.getByRole('button', { name: 'Editar' }) as HTMLButtonElement
  await waitFor(() => expect(edit.disabled).toBe(false))
  fireEvent.click(edit)
  expect(screen.getByLabelText('Córners · Local')).toHaveProperty('value', '0')
  expect(screen.getByLabelText('Córners · Visitante')).toHaveProperty('value', '')
  fill('Goles local', '2')
  fireEvent.click(screen.getByRole('button', { name: 'Guardar cambios' }))
  await screen.findByText('Norte 2 – 1 Sur')
  const remove = screen.getByRole('button', { name: 'Eliminar' }) as HTMLButtonElement
  await waitFor(() => expect(remove.disabled).toBe(false))
  fireEvent.click(remove)
  expect(request.mock.calls.some(([, options]) => options?.method === 'DELETE')).toBe(false)
  fireEvent.click(screen.getByRole('button', { name: 'Confirmar eliminación' }))
  expect(await screen.findByText('Todavía no hay partidos en este espacio.')).toBeDefined()
  for (const method of ['PUT', 'DELETE']) {
    const call = request.mock.calls.find(([, options]) => options?.method === method)
    expect(call?.[0]).toContain('expected_updated_at=')
  }
})

it('dirige a los catálogos cuando faltan equipos', async () => {
  openPage(1)
  expect(await screen.findByRole('link', { name: 'dos equipos' })).toHaveProperty('pathname', '/equipos')
  expect(screen.queryByRole('button', { name: 'Guardar partido' })).toBeNull()
})

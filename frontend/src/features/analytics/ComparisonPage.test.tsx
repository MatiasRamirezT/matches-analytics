// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, it, vi } from 'vitest'
// Cargar Recharts durante la importación de la suite separa su coste del tiempo de interacción.
import './ComparisonCharts'
import App from '../../App'
import { setOwnerToken } from '../../api/owner'

afterEach(() => { cleanup(); setOwnerToken(''); vi.unstubAllGlobals() })

function open(path: string) {
  const spaces = [{ id: 1, name: 'Público', created_at: '2026-01-01T00:00:00Z' }]
  const teams = ['Norte', 'Sur', 'Oeste'].map((name, i) => ({ name, workspace_id: 1, id: i + 1 }))
  const metric = { code: 'corners', name: 'Córners', unit: 'count', average: 0, sample_size: 1 }
  const request = vi.fn(async (input: string, options?: RequestInit) => {
    const url = new URL(input, 'http://localhost')
    const owner = new Headers(options?.headers).get('Authorization') === 'Bearer fixture'
    switch (url.pathname.split('/').pop()) {
      case 'session': return new Response(null, { status: owner ? 204 : 401 })
      case 'workspaces': return Response.json(owner ? [...spaces, { ...spaces[0], id: 2, name: 'Privado' }] : spaces)
      case 'comparison': {
        const possession = { ...metric, code: 'possession', name: 'Posesión', unit: 'percent', average: 50, sample_size: 3 }
        return Response.json({ first: [metric, possession], second: [{ ...metric, average: null, sample_size: 0 }, possession],
          coincidences: [{ code: 'match_corners', name: 'Córners totales del partido', unit: 'count',
            direction: 'under', threshold: 9.5, first_sample: 3, second_sample: 3, first_hits: 2, second_hits: 3 }] })
      }
      case 'head-to-head': return Response.json([])
      case 'teams': return Response.json(teams)
      default: return Response.json([])
    }
  })
  vi.stubGlobal('fetch', request)
  const cache = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(<QueryClientProvider client={cache}><MemoryRouter initialEntries={[path]}><App /></MemoryRouter></QueryClientProvider>)
  return request
}

it('permite cambiar equipos y muestras como visitante', async () => {
  const request = open('/')
  const home = await screen.findByRole('combobox', { name: 'Equipo local' })
  const away = screen.getByRole('combobox', { name: 'Equipo visitante' })
  expect(home).toHaveProperty('value', '')
  expect(away).toHaveProperty('value', '')
  fireEvent.change(home, { target: { value: '1' } })
  expect(within(away).getByRole('option', { name: 'Norte' })).toHaveProperty('disabled', true)
  expect(request.mock.calls.some(([url]) => url.includes('/analytics/'))).toBe(false)
  fireEvent.change(away, { target: { value: '2' } })
  expect(await screen.findByText('1 partido · muy pequeña')).toBeDefined()
  expect(screen.getByText('Sin dato')).toBeDefined()
  expect(screen.getByText('2 de 3')).toBeDefined()
  expect(screen.getByText('3 de 3')).toBeDefined()
  const selectMetric = await screen.findByLabelText('Métrica del gráfico')
  expect(screen.getByText('Sin medición')).toBeDefined()
  fireEvent.change(selectMetric, { target: { value: 'possession' } })
  expect(screen.getAllByText('50 % · 3 partidos')).toHaveLength(2)
  fireEvent.click(screen.getByRole('button', { name: 'Radar' }))
  expect(screen.getByText(/El radar requiere/)).toBeDefined()
  fireEvent.change(away, { target: { value: '3' } })
  fireEvent.change(screen.getByLabelText('Condición de Norte'), { target: { value: 'ALL' } })
  fireEvent.change(screen.getByLabelText('Partidos por equipo'), { target: { value: '5' } })
  await waitFor(() => expect(request.mock.calls.some(([url]) => url.includes('first=1&second=3&first_side=ALL&second_side=AWAY&last_n=5'))).toBe(true))
  expect(await screen.findByRole('button', { name: 'Radar' })).toHaveProperty('ariaPressed', 'true')
  fireEvent.click(screen.getByRole('button', { name: 'Barras' }))
  expect(screen.getByLabelText('Métrica del gráfico')).toHaveProperty('value', 'possession')
  expect(request.mock.calls.every(([, opts]) => !opts?.method && !new Headers(opts?.headers).has('Authorization'))).toBe(true)
  fireEvent.change(home, { target: { value: '' } })
  expect(screen.queryByRole('heading', { name: 'Promedios por partido' })).toBeNull()
})

it('habilita la edición solo tras validar la clave y descarta los datos privados al salir', async () => {
  open('/propietariologin')
  expect(screen.queryByRole('button', { name: 'Crear equipo' })).toBeNull()
  const key = screen.getByLabelText('Clave del propietario')
  fireEvent.change(key, { target: { value: 'incorrecta' } })
  fireEvent.click(screen.getByRole('button', { name: 'Entrar a edición' }))
  expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'Clave de propietario no válida.')
  fireEvent.change(key, { target: { value: 'fixture' } })
  fireEvent.click(screen.getByRole('button', { name: 'Entrar a edición' }))
  expect(await screen.findByRole('button', { name: 'Crear equipo' })).toBeDefined()
  expect(screen.getByRole('option', { name: 'Privado' })).toBeDefined()
  fireEvent.click(screen.getByRole('button', { name: 'Salir de edición' }))
  await screen.findByRole('combobox', { name: 'Equipo local' })
  expect(screen.queryByRole('option', { name: 'Privado' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Crear equipo' })).toBeNull()
  fireEvent.click(screen.getByRole('link', { name: 'Partidos' }))
  await screen.findByRole('heading', { name: 'Partidos registrados' })
  expect(screen.queryByText('Registrar partido')).toBeNull()
  expect(screen.queryByText('Añadir métrica al catálogo global')).toBeNull()
})

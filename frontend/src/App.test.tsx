// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import App from './App'
import { MemoryRouter } from 'react-router-dom'

function renderCatalog(path = '/') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}><App /></MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  localStorage.clear()
})

it('navega a la comparación pública sin equipos disponibles', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json([])))
  renderCatalog('/comparaciones')
  await screen.findByText('Todavía no hay espacios de trabajo.')
  const link = screen.getByRole('link', { name: 'Comparaciones' })
  expect(screen.getByRole('heading', { name: 'Comparar equipos' })).toBeDefined()
  expect(link.getAttribute('aria-current')).toBe('page')
  expect(screen.queryByRole('link', { name: 'Inicio' })).toBeNull()
  expect(document.querySelector('a[href*="propietariologin"]')).toBeNull()
  expect(screen.queryByText('Acceso del propietario')).toBeNull()
  expect(await screen.findByText('Todavía no hay espacios de trabajo.')).toBeDefined()
})

it('mantiene el tema seleccionado al volver a abrir una ruta', () => {
  const first = renderCatalog('/equipos')
  fireEvent.click(screen.getByRole('button', { name: 'Tema claro' }))
  first.unmount()
  renderCatalog('/partidos')
  expect(document.documentElement.dataset.theme).toBe('light')
  expect(screen.getByRole('button', { name: 'Tema claro' }).getAttribute('aria-pressed')).toBe('true')
})

it('recupera una dirección desconocida con un enlace a inicio', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json([])))
  renderCatalog('/ruta-desconocida')
  fireEvent.click(screen.getByRole('link', { name: 'Volver al inicio' }))
  expect(await screen.findByText('Todavía no hay espacios de trabajo.')).toBeDefined()
})

it('carga los equipos del espacio público desde la portada', async () => {
  const request = vi.fn().mockResolvedValueOnce(Response.json([
    { id: 42, name: 'Liga distrital', created_at: '2026-11-30T17:00:00Z' },
  ])).mockResolvedValueOnce(Response.json([]))
  vi.stubGlobal('fetch', request)
  renderCatalog()
  expect(screen.getByRole('status').textContent).toMatch(/Cargando/)
  expect(await screen.findByText('Se necesitan dos equipos en este espacio para comparar.')).toBeDefined()
  expect(request).toHaveBeenCalledWith('/api/v1/workspaces', expect.objectContaining({ signal: expect.anything() }))
  expect(request).toHaveBeenCalledWith('/api/v1/teams?workspace_id=42', expect.objectContaining({ signal: expect.anything() }))
  expect(screen.queryByRole('heading', { name: 'Catálogo' })).toBeNull()
})

it('muestra un catálogo vacío', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json([])))
  renderCatalog()
  expect(await screen.findByText('Todavía no hay espacios de trabajo.')).toBeDefined()
})

it.each([
  () => new Response(null, { status: 503 }),
  () => Response.json([{ id: 'incorrecto' }]),
])('permite reintentar tras un fallo de HTTP o de contrato', async (failedResponse) => {
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce(failedResponse())
    .mockResolvedValueOnce(Response.json([])))
  renderCatalog()
  expect(await screen.findByRole('alert')).toBeDefined()
  fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }))
  expect(await screen.findByText('Todavía no hay espacios de trabajo.')).toBeDefined()
  expect(screen.queryByRole('alert')).toBeNull()
})

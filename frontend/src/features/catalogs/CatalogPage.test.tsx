// @vitest-environment jsdom
import { OwnerContext } from '../../api/owner'
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import CatalogPage from './CatalogPage'
import type { CatalogItem, CatalogKind } from '../../api/catalogs'

const spaces = [1, 2].map(id => ({ id, name: 'Espacio ' + id, created_at: '2026-11-30T17:00:00Z' }))

function openCatalog(kind: CatalogKind, initial: CatalogItem[] = []) {
  let items = [...initial]
  const request = vi.fn(async (url: string, options: RequestInit = {}) => {
    if (url === '/api/v1/workspaces') return Response.json(spaces)
    const location = new URL(url, 'http://localhost')
    const workspace = Number(location.searchParams.get('workspace_id'))
    const path = '/api/v1/' + kind
    if (options.method === 'POST' && location.pathname === path) {
      const { name } = JSON.parse(String(options.body))
      if (items.some(item => item.name === name)) return Response.json({ detail: 'Nombre duplicado.' }, { status: 409 })
      items.push({ id: 3, workspace_id: workspace, name })
      return Response.json(items.at(-1), { status: 201 })
    }
    if (options.method === 'PATCH') {
      items[0] = { ...items[0], ...JSON.parse(String(options.body)) }
      return Response.json(items[0])
    }
    if (options.method === 'DELETE') {
      if (location.pathname.endsWith('/logo')) {
        items[0] = { ...items[0], logo_path: null }
        return new Response(null, { status: 204 })
      }
      items = []
      return new Response(null, { status: 204 })
    }
    if (options.method === 'POST' && location.pathname.endsWith('/logo')) {
      items[0] = { ...items[0], logo_path: 'updated.png' }
      return Response.json(items[0])
    }
    if (location.pathname === path) return Response.json(items.filter(item => item.workspace_id === workspace))
    throw new Error('Petición inesperada')
  })
  vi.stubGlobal('fetch', request)
  const cache = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(<QueryClientProvider client={cache}><OwnerContext.Provider value><CatalogPage kind={kind} /></OwnerContext.Provider></QueryClientProvider>)
  return request
}

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

it.each([['teams', 'equipo'], ['competitions', 'competición']] as const)('gestiona %s en el espacio seleccionado', async (kind, singular) => {
  const request = openCatalog(kind)
  await screen.findByText(/Todavía no hay/)
  const create = screen.getByRole('button', { name: 'Crear ' + singular })
  fireEvent.click(create)
  expect(await screen.findByText('Escribe un nombre.')).toBeDefined()
  fireEvent.change(screen.getByLabelText('Nombre'), { target: { value: '  Capital  ' } })
  fireEvent.click(create)
  const edit = await screen.findByRole('button', { name: 'Editar Capital' })
  expect(request).toHaveBeenCalledWith('/api/v1/' + kind + '?workspace_id=1', expect.objectContaining({ body: '{"name":"Capital"}' }))
  await waitFor(() => expect((edit as HTMLButtonElement).disabled).toBe(false))
  fireEvent.click(edit)
  fireEvent.change(screen.getByLabelText('Nombre'), { target: { value: 'Capital Norte' } })
  fireEvent.click(screen.getByRole('button', { name: 'Guardar nombre' }))
  const remove = await screen.findByRole('button', { name: 'Eliminar Capital Norte' })
  await waitFor(() => expect((remove as HTMLButtonElement).disabled).toBe(false))
  fireEvent.click(remove)
  expect(request.mock.calls.some(([, options]) => options?.method === 'DELETE')).toBe(false)
  fireEvent.click(screen.getByRole('button', { name: 'Confirmar eliminación' }))
  expect(await screen.findByText(/Todavía no hay/)).toBeDefined()
})

it('muestra el conflicto y separa los datos y formularios al cambiar de espacio', async () => {
  const request = openCatalog('teams', [{ id: 7, name: 'Sur', workspace_id: 1 }])
  await screen.findByText('Sur')
  fireEvent.change(screen.getByLabelText('Nombre'), { target: { value: 'Sur' } })
  fireEvent.click(screen.getByRole('button', { name: 'Crear equipo' }))
  expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'Nombre duplicado.')
  fireEvent.change(screen.getByLabelText('Espacio de trabajo'), { target: { value: '2' } })
  await screen.findByText(/Todavía no hay equipos/)
  expect(screen.queryByText('Sur')).toBeNull()
  expect(screen.getByLabelText('Nombre')).toHaveProperty('value', '')
  expect(request).toHaveBeenCalledWith('/api/v1/teams?workspace_id=2', expect.anything())
})

it('valida el archivo y carga el escudo como multipart', async () => {
  const request = openCatalog('teams', [{ id: 7, name: 'Sur', workspace_id: 1 }])
  const input = await screen.findByLabelText('Escudo de Sur')
  fireEvent.change(input, { target: { files: [new File(['x'], 'texto.txt', { type: 'text/plain' })] } })
  expect(await screen.findByRole('alert')).toHaveProperty('textContent', expect.stringContaining('2 MiB'))
  fireEvent.change(input, { target: { files: [new File(['image'], 'sur.png', { type: 'image/png' })] } })
  await screen.findByText('Cambiar escudo')
  expect(request).toHaveBeenCalledWith('/api/v1/teams/7/logo?workspace_id=1', expect.objectContaining({ method: 'POST', body: expect.any(FormData) }))
  const remove = screen.getByRole('button', { name: 'Quitar escudo de Sur' })
  await waitFor(() => expect((remove as HTMLButtonElement).disabled).toBe(false))
  fireEvent.click(remove)
  fireEvent.click(screen.getByRole('button', { name: 'Confirmar eliminación' }))
  expect(await screen.findByText('Subir escudo')).toBeDefined()
  expect(screen.getByText('Sur')).toBeDefined()
})

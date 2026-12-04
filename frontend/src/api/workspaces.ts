import { apiFetch } from './owner'
import { z } from 'zod'

const catalogSchema = z.array(z.object({
  id: z.number().int(),
  name: z.string(),
  created_at: z.iso.datetime({ offset: true }),
}))

export const apiBase = (import.meta.env.VITE_API_BASE_URL ?? '/api/v1').replace(/\/+$/, '')

export async function fetchWorkspaces(signal: AbortSignal) {
  const response = await apiFetch(`${apiBase}/workspaces`, {
    signal,
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) throw new Error('No se pudo cargar el catálogo.')
  return catalogSchema.parse(await response.json())
}

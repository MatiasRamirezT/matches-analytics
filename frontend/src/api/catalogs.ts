import { apiFetch } from './owner'
import { z } from 'zod'
import { apiBase } from './workspaces'

export type CatalogKind = 'teams' | 'competitions'
export const nameSchema = z.object({ name: z.string().trim().min(1, 'Escribe un nombre.').max(150, 'Máximo 150 caracteres.') })
const itemSchema = z.object({ id: z.number().int(), workspace_id: z.number().int(), name: z.string(), logo_path: z.string().nullable().optional() })
export type CatalogItem = z.infer<typeof itemSchema>

export function catalogUrl(kind: CatalogKind, workspace: number, suffix = '') {
  return `${apiBase}/${kind}${suffix}?workspace_id=${workspace}`
}

export async function request(url: string, options: RequestInit) {
  const response = await apiFetch(url, options)
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new Error(typeof error?.detail === 'string' ? error.detail : 'No se pudo completar la operación.')
  }
  return response
}

export async function listCatalog(kind: CatalogKind, workspace: number, signal: AbortSignal) {
  const response = await request(catalogUrl(kind, workspace), { signal })
  return z.array(itemSchema).parse(await response.json())
}

export type CatalogAction =
  | { action: 'create'; name: string }
  | { action: 'rename'; id: number; name: string }
  | { action: 'delete'; id: number }
  | { action: 'removeLogo'; id: number }
  | { action: 'logo'; id: number; file: File }

export async function changeCatalog(kind: CatalogKind, workspace: number, change: CatalogAction) {
  const suffix = 'id' in change ? '/' + change.id : ''
  const url = catalogUrl(kind, workspace, suffix)
  if (change.action === 'delete' || change.action === 'removeLogo') {
    const target = change.action === 'removeLogo' ? catalogUrl(kind, workspace, suffix + '/logo') : url
    await request(target, { method: 'DELETE' })
  } else if (change.action === 'logo') {
    const body = new FormData()
    body.append('file', change.file)
    await request(catalogUrl(kind, workspace, suffix + '/logo'), { method: 'POST', body })
  } else {
    await request(url, {
      method: change.action === 'create' ? 'POST' : 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: change.name }),
    })
  }
}

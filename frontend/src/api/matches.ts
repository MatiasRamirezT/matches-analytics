import { z } from 'zod'
import { apiBase } from './workspaces'
import { request } from './catalogs'

const sideSchema = z.object({
  team_id: z.number().int(), team_name: z.string(), goals: z.number().int(),
  statistics: z.record(z.string(), z.string()),
})
const matchSchema = z.object({
  id: z.number().int(), played_on: z.iso.date(), updated_at: z.iso.datetime({ offset: true }),
  competition_id: z.number().int(), competition_name: z.string(), home: sideSchema, away: sideSchema,
})
const typeSchema = z.object({
  code: z.string(), name: z.string(), value_kind: z.enum(['INTEGER', 'DECIMAL']),
  unit: z.string(), min_value: z.string(), max_value: z.string().nullable(), is_active: z.boolean(),
})
export type Match = z.infer<typeof matchSchema>
export type StatType = z.infer<typeof typeSchema>
export type Side = 'home' | 'away'
type Participant = { team_id: number; goals: number; statistics: Record<string, string> }
export type MatchInput = { played_on: string; competition_id: number } & Record<Side, Participant>

export async function fetchTypes(signal: AbortSignal) {
  return z.array(typeSchema).parse(await (await request(apiBase + '/stat-types', { signal })).json())
}

function url(workspace: number, match?: Match) {
  const params = new URLSearchParams({ workspace_id: String(workspace) })
  if (match) params.set('expected_updated_at', match.updated_at)
  return apiBase + '/matches' + (match ? '/' + match.id : '') + '?' + params
}

export async function fetchMatches(workspace: number, signal: AbortSignal) {
  const response = await request(url(workspace), { signal })
  return z.array(matchSchema).parse(await response.json())
}

export async function saveMatch(workspace: number, body: MatchInput, previous?: Match) {
  await request(url(workspace, previous), {
    method: previous ? 'PUT' : 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  })
}

export async function removeMatch(workspace: number, match: Match) {
  await request(url(workspace, match), { method: 'DELETE' })
}

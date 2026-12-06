import { z } from 'zod'
import { apiBase } from './workspaces'
import { request } from './catalogs'

export type SideFilter = 'HOME' | 'AWAY' | 'ALL'
const metric = z.object({
  code: z.string(), name: z.string(), unit: z.string(), average: z.number().nullable(), sample_size: z.number().int(),
})
const frequency = z.object({
  name: z.string(), unit: z.string(), direction: z.enum(['over', 'under']),
  first_sample: z.number().int(), second_sample: z.number().int(),
  code: z.string(), threshold: z.number(), first_hits: z.number().int(), second_hits: z.number().int(),
})
const comparison = z.object({ first: z.array(metric), second: z.array(metric), coincidences: z.array(frequency) })
const encounters = z.array(z.object({
  match_id: z.number(), played_on: z.iso.date(), first_side: z.enum(['HOME', 'AWAY']),
  first_goals: z.number(), second_goals: z.number(),
}))
export type Metric = z.infer<typeof metric>
export type Comparison = z.infer<typeof comparison>
export type Encounter = z.infer<typeof encounters>[number]

function pair(workspace: number, first: number, second: number) {
  return new URLSearchParams({ workspace_id: String(workspace), first: String(first), second: String(second) })
}

export async function fetchComparison(workspace: number, first: number, second: number,
  firstSide: SideFilter, secondSide: SideFilter, lastN: string, signal: AbortSignal) {
  const params = pair(workspace, first, second)
  params.set('first_side', firstSide)
  params.set('second_side', secondSide)
  if (lastN) params.set('last_n', lastN)
  return comparison.parse(await (await request(apiBase + '/analytics/comparison?' + params, { signal })).json())
}

export async function fetchEncounters(workspace: number, first: number, second: number, signal: AbortSignal) {
  const params = pair(workspace, first, second)
  return encounters.parse(await (await request(apiBase + '/analytics/head-to-head?' + params, { signal })).json())
}

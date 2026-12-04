import { expect, it } from 'vitest'
import type { Encounter, Metric } from '../../api/analytics'
import { profileData, recentEncounters } from './chartData'

function metric(code: string, average: number | null): Metric {
  return { code, name: code, unit: code === 'possession' ? 'percent' : 'count', sample_size: average === null ? 0 : 3, average }
}

it('normaliza cada eje por código y conserva el cero medido aunque se reordenen las métricas', () => {
  const data = profileData({
    first: [metric('goals_for', 0), metric('corners', 0), metric('possession', 60), metric('total_shots', null)],
    second: [metric('possession', 30), metric('total_shots', 8), metric('goals_for', 0), metric('corners', 4)],
    coincidences: [],
  })
  expect(data).toEqual([
    { label: 'A favor', first: 0, second: 0 }, { label: 'Posesión', first: 100, second: 50 },
    { label: 'Córners', first: 0, second: 100 },
  ])
})

it('traza los últimos diez cruces en orden cronológico sin intercambiar goles por localía', () => {
  const matches: Encounter[] = Array.from({ length: 12 }, (_, i) => ({
    match_id: 12 - i, played_on: '2026-01-01', first_side: i % 2 ? 'AWAY' : 'HOME', first_goals: i, second_goals: 0,
  }))
  const data = recentEncounters(matches)
  expect(data.map(h => h.match_id)).toEqual([3, 4, 5, 6, 7, 8, 9, 10, 11, 12])
  expect(data[0]).toMatchObject({ first_goals: 9, second_goals: 0, first_side: 'AWAY' })
  expect(matches[0].match_id).toBe(12)
  expect(recentEncounters([])).toEqual([])
})

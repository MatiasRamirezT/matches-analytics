import type { Comparison, Encounter } from '../../api/analytics'

// Los ejes son estables aunque cambie el catálogo de métricas personalizadas.
const profileAxes = [
  ['goals_for', 'A favor'], ['total_shots', 'Tiros'], ['shots_on_target', 'A puerta'],
  ['possession', 'Posesión'], ['corners', 'Córners'], ['goals_against', 'En contra'],
] as const

export function profileData(comparison: Comparison) {
  const first = new Map(comparison.first.map(m => [m.code, m.average]))
  const second = new Map(comparison.second.map(m => [m.code, m.average]))
  return profileAxes.flatMap(([code, label]) => {
    const a = first.get(code), b = second.get(code)
    if (a == null || b == null) return []
    const highest = Math.max(a, b)
    return [{ label, first: highest ? 100 * a / highest : 0, second: highest ? 100 * b / highest : 0 }]
  })
}

export function recentEncounters(matches: Encounter[]) {
  // El endpoint ya ordena por fecha e id descendentes. El eje se lee de antiguo a reciente.
  return matches.slice(0, 10).reverse()
}

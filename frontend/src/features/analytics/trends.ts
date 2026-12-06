import type { Comparison } from '../../api/analytics'

type Line = Comparison['coincidences'][number]

export function strongestTrends(lines: Line[]): Line[] {
  const scored = lines.flatMap(line => {
    const sample = Math.min(line.first_sample, line.second_sample)
    if (sample < 3) return []
    const first = line.first_hits / line.first_sample
    const second = line.second_hits / line.second_sample
    const lower = Math.min(first, second)
    if (lower < 0.5) return []
    return [{ line, lower, higher: Math.max(first, second), sample }]
  })
  const compare = (a: typeof scored[number], b: typeof scored[number]) =>
    b.lower - a.lower || b.higher - a.higher || b.sample - a.sample ||
    Number(b.line.code === 'match_corners') - Number(a.line.code === 'match_corners')

  scored.sort(compare)
  return scored.filter(row => compare(row, scored[0]) === 0).map(row => row.line)
}

import { expect, it } from 'vitest'
import { strongestTrends } from './trends'

function line(direction: 'under' | 'over', threshold: number, first_hits: number, second_hits: number, code = 'match_corners') {
  return { code, name: code, unit: 'count', direction, threshold, first_hits, second_hits, first_sample: 5, second_sample: 6 }
}

it('selecciona ambas líneas de córners empatadas en Everton–Fulham', () => {
  const winners = [line('under', 10.5, 4, 3), line('under', 11.5, 4, 3)]
  const lines = [line('over', 7.5, 2, 4), line('over', 8.5, 1, 4), line('over', 9.5, 1, 4),
    line('under', 9.5, 4, 2), ...winners, line('over', 4.5, 1, 4, 'corners'), line('over', 3.5, 4, 3, 'shots_on_target')]
  expect(strongestTrends(lines)).toEqual(winners)
  const shots = line('over', 3.5, 4, 5, 'shots_on_target')
  expect(strongestTrends([...lines, shots])).toEqual([shots])
})

it('omite muestras pequeñas, ausentes y frecuencias con escaso apoyo de un equipo', () => {
  expect(strongestTrends([line('over', 4.5, 5, 2), { ...line('under', 11.5, 2, 6), first_sample: 2 },
    { ...line('over', 9.5, 0, 6), first_sample: 0 }])).toEqual([])
})

import {
  Bar, BarChart, CartesianGrid, Line, LineChart, PolarAngleAxis, PolarGrid, PolarRadiusAxis,
  Radar, RadarChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import type { Comparison, Encounter, Metric } from '../../api/analytics'
import { profileData, recentEncounters } from './chartData'
import './charts.css'

const colors = { first: 'var(--gold)', second: 'var(--chart-second)' }
const tick = { fill: 'var(--muted)', fontSize: 12 }
const tooltipStyle = { color: 'var(--text)', backgroundColor: 'var(--surface)', border: '1px solid var(--rule)', borderRadius: 8 }
const number = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 2 })
type Teams = { firstName: string; secondName: string }

function Legend({ firstName, secondName }: Teams) {
  return <ul className="chart-key" aria-label="Equipos del gráfico">
    <li><i aria-hidden="true" />{firstName}</li><li><i aria-hidden="true" />{secondName}</li>
  </ul>
}

function reading(metric?: Metric) {
  if (metric?.average == null) return 'Sin medición'
  return number.format(metric.average) + (metric.unit === 'percent' ? ' %' : '') +
    ' · ' + metric.sample_size + (metric.sample_size === 1 ? ' partido' : ' partidos')
}

type AverageChartProps = Teams & {
  comparison: Comparison
  view: 'bars' | 'radar'
  setView: (view: 'bars' | 'radar') => void
  code: string
  setCode: (code: string) => void
}

export function AverageCharts({ comparison, firstName, secondName, view, setView, code, setCode }: AverageChartProps) {
  const first = comparison.first.find(m => m.code === code) ?? comparison.first[0]
  if (!first) return null
  const second = comparison.second.find(m => m.code === first.code)
  const percent = first.unit === 'percent'
  const axes = view === 'radar' ? profileData(comparison) : []
  return <figure className="comparison-figure">
    <figcaption>Comparación visual</figcaption>
    <div className="chart-controls">
      <div className="chart-switch" role="group" aria-label="Tipo de gráfico">
        <button type="button" aria-pressed={view === 'bars'} onClick={() => setView('bars')}>Barras</button>
        <button type="button" aria-pressed={view === 'radar'} onClick={() => setView('radar')}>Radar</button>
      </div>
      {view === 'bars' && <label>Métrica del gráfico<select value={first.code} onChange={e => setCode(e.target.value)}>
        {comparison.first.map(m => <option key={m.code} value={m.code}>{m.name}</option>)}</select></label>}
    </div>
    {view === 'bars' ? <>
      {first.average == null && second?.average == null ? <p>Sin mediciones para esta métrica con los filtros elegidos.</p> :
        <ResponsiveContainer width="100%" height={180}>
          <BarChart title={'Promedios de ' + first.name} data={[{ metric: first.name, first: first.average, second: second?.average ?? null }]}
            barGap={12} margin={{ top: 12, right: 14, bottom: 5, left: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--rule)" strokeDasharray="3 4" />
            <XAxis dataKey="metric" hide />
            <YAxis width={48} tick={tick} axisLine={false} tickLine={false}
              domain={[0, percent ? 100 : (max: number) => Math.max(1, max)]}
              tickFormatter={value => number.format(value) + (percent ? '%' : '')} />
            <Tooltip contentStyle={tooltipStyle} cursor={{ fill: 'var(--gold-wash)' }}
              formatter={value => number.format(Number(value)) + (percent ? ' %' : '')} />
            <Bar dataKey="first" name={firstName} fill={colors.first} maxBarSize={64} radius={[5, 5, 0, 0]} isAnimationActive={false} />
            <Bar dataKey="second" name={secondName} fill={colors.second} maxBarSize={64} radius={[5, 5, 0, 0]} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>}
      <dl className="chart-readings"><div><dt>{firstName}</dt><dd>{reading(first)}</dd></div>
        <div><dt>{secondName}</dt><dd>{reading(second)}</dd></div></dl>
    </> : axes.length < 3 ? <p>El radar requiere mediciones de ambos equipos en al menos tres métricas del perfil.</p> : <>
      <Legend firstName={firstName} secondName={secondName} />
      <ResponsiveContainer width="100%" height={260}>
        <RadarChart title="Perfil relativo de los equipos" data={axes} outerRadius="58%">
          <PolarGrid stroke="var(--rule)" /><PolarAngleAxis dataKey="label" tick={tick} />
          <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
          <Tooltip contentStyle={tooltipStyle} formatter={value => number.format(Number(value)) + ' / 100'} />
          <Radar dataKey="first" name={firstName} stroke={colors.first} fill={colors.first} fillOpacity={0.15} strokeWidth={2} isAnimationActive={false} />
          <Radar dataKey="second" name={secondName} stroke={colors.second} fill={colors.second} fillOpacity={0.08} strokeWidth={2} strokeDasharray="5 3" isAnimationActive={false} />
        </RadarChart>
      </ResponsiveContainer>
      <p className="hint">En cada eje, el promedio mayor vale 100. Si ambos promedios son cero, ambos quedan en el centro. La tabla muestra los valores y las muestras originales.</p>
    </>}
  </figure>
}

export function EncounterChart({ matches, firstName, secondName }: Teams & { matches: Encounter[] }) {
  const data = recentEncounters(matches)
  if (!data.length) return null
  const dates = new Map(data.map(match => [match.match_id, match.played_on]))
  return <figure className="comparison-figure">
    <figcaption>Goles en los últimos cruces</figcaption>
    <p className="hint">{data.length === 1 ? 'Un encuentro registrado.' : data.length + ' encuentros, del más antiguo al más reciente.'}</p>
    <Legend firstName={firstName} secondName={secondName} />
    <ResponsiveContainer width="100%" height={215}>
      <LineChart title="Goles por enfrentamiento directo" data={data} margin={{ top: 12, right: 22, bottom: 5, left: 0 }}>
        <CartesianGrid vertical={false} stroke="var(--rule)" strokeDasharray="3 4" />
        <XAxis dataKey="match_id" tick={tick} tickLine={false} minTickGap={18} padding={{ left: 10, right: 10 }}
          tickFormatter={id => dates.get(id)?.slice(5) ?? ''} />
        <YAxis allowDecimals={false} domain={[0, (max: number) => Math.max(1, max)]} width={38} tick={tick} axisLine={false} tickLine={false} />
        <Tooltip labelFormatter={id => dates.get(Number(id))} contentStyle={tooltipStyle} />
        <Line dataKey="first_goals" name={firstName} stroke={colors.first} strokeWidth={3} dot={{ r: 4 }} isAnimationActive={false} />
        <Line dataKey="second_goals" name={secondName} stroke={colors.second} strokeWidth={2} strokeDasharray="5 3" dot={{ r: 2 }} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  </figure>
}

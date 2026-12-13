import { useId } from 'react'
import type { ReactNode } from 'react'
import { LineChart, Line, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts'
import type { Session } from '@/state/session'
import { finalMonth } from '@/content/portal'
import { number, percent, type Valid } from '@/domain/display'
import { text } from '@/i18n/localized'

type Series = { name: string; color: number; dash?: string }
type Point = { x: string; values: (number | null)[] }
export const color = (i: number) => 'var(--series-' + i + ')'

export function Plot({ title, series, points, probability = false, axis, probabilityDomain, scaleControls, scaleNote, selectedX,
  card = true, showTitle = true }: {
  title: string; series: Series[]; points: Point[]; probability?: boolean; axis?: string
  probabilityDomain?: [number, number]; scaleControls?: ReactNode; scaleNote?: string; selectedX?: string
  card?: boolean; showTitle?: boolean
}) {
  const description = useId()
  const format = probability ? percent : number
  const content = <>
    {(showTitle || scaleControls) && <div className="between plot-heading">
      {showTitle && <h2>{title}</h2>}{scaleControls}
    </div>}
    <div className="row">{series.map(line => <span className="legend" key={line.name}>
      <span className="swatch" style={{ background: color(line.color) }}/>{line.name}
    </span>)}</div>
    <div className="sr-only" id={description}>
      {text.access.chart} · {series.map((line,i) => {
        const samples = points.filter(p => p.values[i] != null)
        const first = samples[0], last = samples.at(-1)
        if (!first || !last) return line.name + ' · ' + text.general.noValue
        const describe = (p: Point) => p.x + ' · ' + format(p.values[i]!)
        return line.name + ' · ' + describe(first) + (first === last ? '' : ' → ' + describe(last))
      }).join('. ')}
    </div>
    <div className="chart" role="img" aria-label={title} aria-describedby={description}>
      <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 400, height: 288 }}>
        <LineChart accessibilityLayer={false} data={points} margin={{ left: 0, right: 16, bottom: 4, top: 8 }}>
          <CartesianGrid stroke="var(--color-slate-200)" vertical={false}/>
          <XAxis dataKey="x" tick={{fill:"#334155"}} fontSize={12} minTickGap={12}/>
          <YAxis width={55} tick={{fill:"#334155"}} fontSize={12} tickFormatter={format}
            domain={probability ? probabilityDomain ?? [0,1] : ['auto','auto']}/>
          <Tooltip formatter={v => format(Number(v))}/>
          {selectedX && <ReferenceLine x={selectedX} stroke="#506c7a" strokeDasharray="4 4"/>}
          {series.map((line,i) => <Line key={line.name} dataKey={'values[' + i + ']'} name={line.name}
            isAnimationActive={false} stroke={color(line.color)} strokeWidth={2.5} strokeDasharray={line.dash} dot={{ r: 3 }}/>)}
        </LineChart>
      </ResponsiveContainer>
    </div>
    {scaleNote && <p className="muted chart-scale-note">{scaleNote}</p>}
    <details><summary>{text.general.chartData}</summary><div className="scroll" tabIndex={0} role="region" aria-label={text.access.data}><table>
      <thead><tr><th>{axis ?? (title === text.pro.curves ? text.general.month : text.general.visit)}</th>{series.map(l => <th key={l.name}>{l.name}</th>)}</tr></thead>
      <tbody>{points.map(p => <tr key={p.x}><th>{p.x}</th>{p.values.map((v,i) =>
        <td key={i}>{v == null ? text.general.noValue : format(v)}</td>)}</tr>)}</tbody>
    </table></div></details>
  </>
  return card ? <section className="card">{content}</section> : <div className="plot-content">{content}</div>
}

function eventSeries(s: Session) {
  const styles: Record<string, { color: number; dash?: string }> = {
    sin_evento: { color: 0, dash: '2 3' },
    solo_gastrostomia: { color: 1 },
    solo_vni: { color: 2, dash: '7 4' },
    ambos: { color: 3, dash: '2 3' },
    muerte: { color: 4, dash: '8 3 2 3' },
  }
  return s.model.categorias.map(key => ({ name: text.events[key], ...styles[key] }))
}
export function Curves({ s, v, plain = false, selectedMonth }: { s: Session; v: Valid; plain?: boolean; selectedMonth?: number }) {
  return <Plot title={text.pro.curveTitle} series={eventSeries(s)} probability card={!plain} showTitle={!plain}
    axis={text.pro.curveAxis} selectedX={selectedMonth == null ? undefined : String(selectedMonth)}
    points={s.model.horizonte.valores_s.map((month,i) => ({ x: String(month), values: [v.S[i], ...v.cif[i]] }))}/>
}

export function Evolution({ s }: { s: Session }) {
  const visits = s.predictions
  return <>
    <p className="muted">{text.pro.sparse}</p>
    <Plot title={text.pro.scores} series={[{ name: text.labels.bulbar, color: 1 },
      { name: text.labels.respiratoria, color: 2 }, { name: text.labels.motora, color: 3 }]}
      points={visits.map(({ variables_derivadas: d }, i) => ({ x: s.names[i], values: [d.bulbar, d.respiratoria, d.motora] }))}/>
    <Plot title={text.labels.vc} series={[{ name: text.labels.vc, color: 5 }]}
      points={visits.map((v,i) => ({ x: s.names[i], values: [v.variables_derivadas.vc] }))}/>
    {visits.some(v => v.aplica) ? <Plot title={text.pro.predictions + ' ' + finalMonth + ' ' + text.general.months}
      series={[...eventSeries(s).slice(1), { name: text.events.resp, color: 5 }]} probability
      points={visits.map((v,i) => ({ x: s.names[i], values: v.aplica
        ? [...v.cif[finalMonth - 1], v.p_respiracion_antes_o_a_la_vez[finalMonth - 1]]
      : s.model.categorias.map(() => null) }))}/> : <p className="notice">{text.general.unavailable}</p>}
    {visits.map((v,i) => !v.aplica && <p className="warning" key={i}>{s.names[i]} · {text.general.notApplicable}</p>)}
  </>
}

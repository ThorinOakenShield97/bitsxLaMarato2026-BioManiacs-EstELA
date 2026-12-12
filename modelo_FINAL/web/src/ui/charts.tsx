import { LineChart, Line, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import type { Session } from '@/state/session'
import { finalMonth } from '@/content/portal'
import { number, percent, type Valid } from '@/domain/display'
import es from '@/i18n/es.json'

const g = es.general
type Series = { name: string; color: number }
type Point = { x: string; values: (number | null)[] }
export const color = (i: number) => 'var(--series-' + i + ')'

function Plot({ title, series, points, probability = false }: {
  title: string; series: Series[]; points: Point[]; probability?: boolean
}) {
  const format = probability ? percent : number
  return <section className="card">
    <h2>{title}</h2>
    <div className="row">{series.map(line => <span className="legend" key={line.name}>
      <span className="swatch" style={{ background: color(line.color) }}/>{line.name}
    </span>)}</div>
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 400, height: 288 }}>
        <LineChart data={points} margin={{ left: 0, right: 16, bottom: 4, top: 8 }}>
          <CartesianGrid stroke="var(--color-slate-200)" vertical={false}/>
          <XAxis dataKey="x" fontSize={12} minTickGap={12}/>
          <YAxis width={55} fontSize={12} tickFormatter={format} domain={probability ? [0,1] : [0,'auto']}/>
          <Tooltip formatter={v => format(Number(v))}/>
          {series.map((line,i) => <Line key={line.name} dataKey={'values[' + i + ']'} name={line.name}
            isAnimationActive={false} stroke={color(line.color)} strokeWidth={2.5} dot={{ r: 3 }}/>)}
        </LineChart>
      </ResponsiveContainer>
    </div>
    <details><summary>{g.chartData}</summary><div className="scroll"><table>
      <thead><tr><th>{title === es.pro.curves ? g.month : g.visit}</th>{series.map(l => <th key={l.name}>{l.name}</th>)}</tr></thead>
      <tbody>{points.map(p => <tr key={p.x}><th>{p.x}</th>{p.values.map((v,i) =>
        <td key={i}>{v == null ? g.noValue : format(v)}</td>)}</tr>)}</tbody>
    </table></div></details>
  </section>
}

function eventSeries(s: Session) {
  return s.model.categorias.map((key,i) => ({ name: es.events[key], color: i }))
}
export function Curves({ s, v }: { s: Session; v: Valid }) {
  return <Plot title={es.pro.curves} series={eventSeries(s)} probability
    points={s.model.horizonte.valores_s.map((month,i) => ({ x: String(month), values: [v.S[i], ...v.cif[i]] }))}/>
}

export function Evolution({ s }: { s: Session }) {
  const visits = s.predictions
  return <>
    <p className="muted">{es.pro.sparse}</p>
    <Plot title={es.pro.scores} series={[{ name: es.labels.bulbar, color: 1 }, { name: es.labels.respiratoria, color: 2 }]}
      points={visits.map(({ variables_derivadas: d }, i) => ({ x: s.names[i], values: [d.bulbar, d.respiratoria] }))}/>
    <Plot title={es.labels.vc} series={[{ name: es.labels.vc, color: 5 }]}
      points={visits.map((v,i) => ({ x: s.names[i], values: [v.variables_derivadas.vc] }))}/>
    {visits.some(v => v.aplica) ? <Plot title={es.pro.predictions + ' ' + finalMonth + ' ' + g.months}
      series={[...eventSeries(s).slice(1), { name: es.events.resp, color: 5 }]} probability
      points={visits.map((v,i) => ({ x: s.names[i], values: v.aplica
        ? [...v.cif[finalMonth - 1], v.p_respiracion_antes_o_a_la_vez[finalMonth - 1]]
        : s.model.categorias.map(() => null) }))}/> : <p className="notice">{g.unavailable}</p>}
    {visits.map((v,i) => !v.aplica && <p className="warning" key={i}>{s.names[i]} · {g.notApplicable}</p>)}
  </>
}

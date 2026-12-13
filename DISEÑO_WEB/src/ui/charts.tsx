import { AccessiblePalette, accessibleColors, Marker } from './palette'
import { useContext, useId } from 'react'
import type { ReactNode } from 'react'
import { LineChart, Line, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts'
import { number, percent } from '@/domain/display'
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
  const accessible = useContext(AccessiblePalette)
  const ink = (i: number) => accessible ? accessibleColors[i] : color(i)
  const dash = (line: Series) => accessible && line.color === 2 ? '9 6' : line.dash
  const format = probability ? percent : number
  const content = <>
    {(showTitle || scaleControls) && <div className="between plot-heading">
      {showTitle && <h2>{title}</h2>}{scaleControls}
    </div>}
    <div className="row">{series.map(line => <span className="legend" key={line.name}>
      {accessible ? <svg width="44" height="16" className="shrink-0" aria-hidden="true">
        <path d="M0 8H44" stroke={ink(line.color)} strokeWidth="3" strokeDasharray={dash(line)}/>
        <Marker index={line.color} x={22} y={8}/>
      </svg> : <span className="swatch" style={{ background: color(line.color) }}/>}{line.name}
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
            isAnimationActive={false} stroke={ink(line.color)} strokeWidth={2.5} strokeDasharray={dash(line)}
            dot={accessible ? ({cx,cy}) => <Marker index={line.color} x={cx} y={cy}/> : { r: 3 }}/>)}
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

import { AccessiblePalette, accessibleColors, Marker } from './palette'
import { useContext, useState } from 'react'
import { months } from '@/content/portal'
import { number, percent, type Valid } from '@/domain/display'
import { text } from '@/i18n/localized'
import type { Session } from '@/state/session'
import { Grid } from './grid'

type Sample = { x: number; values: (number | null)[] }
type Figure = {
  id: string; title: string; labels: string[]; samples: Sample[]
  axis: string; maximum: number; probability?: boolean; marker?: number
}
const inks = ['#23865e','#1674b7','#d98306','#4f5b66']
const strokes = [undefined,'9 6','2 4','9 4 2 4']

function riskFigure(id: string, title: string, axis: string, samples: Sample[], marker?: number): Figure {
  const peak = Math.max(0,...samples.flatMap(p => p.values.map(v => v ?? 0)))
  const step = peak <= .2 ? .05 : .1
  return { id, title, labels: text.pro.causes, samples, axis, probability: true, marker,
    maximum: Math.min(1, Math.max(step, Math.ceil(peak / step) * step)) }
}

export function cumulative(v: Valid, horizon: number) {
  return riskFigure('incidencia', text.pro.curveTitle, text.pro.curveAxis,
    [{ x: 0, values: [0,0,0,0] }, ...v.cif.map((values,i) => ({ x: i+1, values }))], horizon)
}

export function longitudinal(s: Session, horizon: number, count = s.predictions.length): Figure[] {
  const visits = s.predictions.slice(0,count)
  const axis = text.pro.elapsed
  const x = (day: number) => (day - visits[0].dia) / s.model.metadata.reglas.dias_por_mes
  const capacity = visits.map(v => ({ x: x(v.dia), values: [v.visita_agregada.vc ?? null] }))
  return [
    { id: 'subescalas', title: text.pro.scores, maximum: 20, axis,
      labels: [text.labels.bulbar + ' (Q1–3)',text.labels.respiratoria + ' (Q10–11)',text.labels.motora + ' (Q4, Q6–9)'],
      samples: visits.map(({dia,visita_agregada: v}) => ({ x: x(dia), values: [v.bulbar,v.respiratoria,v.motora] })) },
    { id: 'capacidad', title: text.pro.vcTitle, labels: ['FVC / SVC'], samples: capacity, axis,
      maximum: Math.max(100,...capacity.map(p => Math.ceil((p.values[0] ?? 0)/20)*20)) },
    riskFigure('evolucion', [text.pro.estimateAt,horizon,text.general.months,text.pro.byVisit].join(' '), axis,
      visits.map(v => ({ x: x(v.dia), values: v.aplica ? v.cif[horizon-1] : [null,null,null,null] }))),
  ]
}

function formatted(f: Figure, n: number | null) {
  return n == null ? text.general.noValue : f.probability ? percent(n) : number(n)
}

export function Graphic({ f, inspect, accessible }: { f: Figure; accessible: boolean; inspect?: (i: number) => void }) {
  const { labels, samples, maximum } = f
  const end = samples.at(-1)!.x
  const x = (n: number) => end ? 74 + 530*n/end : 339
  const top = 60 + labels.length*21
  const bottom = top + (f.id === 'evolucion' ? 350 : f.probability ? 245 : 150)
  const y = (v: number) => bottom - v/maximum*(bottom-top)
  const colors = accessible ? accessibleColors.slice(1) : f.probability ? inks : ['#1d405c','#347ea5','#788897']
  const ticks = f.id === 'incidencia' ? [0,3,6,9,12] :
    samples.length < 3 ? samples.map(p=>p.x) : Array.from({length:5},(_,i)=>end*i/4)
  return <svg xmlns="http://www.w3.org/2000/svg" viewBox={`0 0 640 ${bottom+76}`} width="100%"
    role="img" aria-label={f.title} fontFamily="Arial, sans-serif" fontSize="16" fill="#435e70">
    <title>{f.title}</title>
    <rect width="100%" height="100%" fill="white"/>
    <text x="12" y="24" fontWeight="bold" fontSize="19" fill="#1d405c">{f.title}</text>
    {labels.map((label,i) => <g key={label} transform={`translate(14 ${46+i*21})`}>
      <path d="M0 0 H38" stroke={colors[i]} strokeWidth="3" strokeDasharray={strokes[i]}/>
      {accessible ? <Marker index={i+1} x={19}/> : <circle cx="19" r="4" fill={colors[i]}/>}<text x="48" y="5">{label}</text>
    </g>)}
    {[0,1,2,3,4].map(t => <g key={t} transform={`translate(0 ${y(maximum*t/4)})`}>
      <line x1="74" x2="604" stroke="#dbe4e8"/><text x="66" y="5" textAnchor="end">{formatted(f,maximum*t/4)}</text>
    </g>)}
    {ticks.map(t => <g key={t}>
      <line x1={x(t)} x2={x(t)} y1={top} y2={bottom} stroke="#e4ecee"/>
      <text x={x(t)} y={bottom+24} textAnchor="middle">{number(Math.round(t*100)/100)}</text>
    </g>)}
    <text x="339" y={bottom+56} textAnchor="middle">{f.axis}</text>
    {f.marker != null && <g>
      <line x1={x(f.marker)} x2={x(f.marker)} y1={top} y2={bottom} stroke="#456475" strokeDasharray="4 4"/>
      <text x={x(f.marker)} textAnchor="middle" y={top-7} fontWeight="bold">{f.marker}</text>
    </g>}
    {labels.map((label,i) => <g key={label} fill={colors[i]}>
      <path stroke={colors[i]} fill="none" strokeWidth="3" strokeDasharray={strokes[i]}
        d={samples.map(({x:n,values},j) => values[i] == null ? '' :
          (samples[j-1]?.values[i] == null ? 'M' : 'L') + x(n) + ' ' + y(values[i])).join(' ')}/>
      {samples.map((p,j) => p.values[i] != null && (accessible
        ? <Marker key={j} index={i+1} x={x(p.x)} y={y(p.values[i])}/>
        : <circle key={j} cx={x(p.x)} cy={y(p.values[i])} r="4"/>))}
    </g>)}
    {samples.every(p => p.values.every(v=>v==null)) && <text x="339" y={y(maximum/2)} textAnchor="middle">{text.pro.noMeasure}</text>}
    {samples.map((p,i) => {
      const left = i ? (x(samples[i-1].x)+x(p.x))/2 : 70
      const right = i+1 < samples.length ? (x(samples[i+1].x)+x(p.x))/2 : 610
      return <rect key={i} x={left} y={top} width={right-left} height={bottom-top} fill="transparent"
        onPointerEnter={() => inspect?.(i)} onClick={() => inspect?.(i)}>
        <title>{labels.map((label,k) => label+' · '+formatted(f,p.values[k])).join('\n')}</title>
      </rect>
    })}
  </svg>
}

export function FigurePanel({ f }: { f: Figure }) {
  const accessible = useContext(AccessiblePalette)
  const [hover,setHover] = useState<number>()
  const point = hover == null ? undefined : f.samples[hover]
  return <div className="figure-panel">
    <div onPointerLeave={() => setHover(undefined)}>
      <Graphic f={f} accessible={accessible} inspect={setHover}/>
      {point && <div className="figure-readout">
        <strong>{text.general.month} {number(point.x)}</strong>
        {point.values.map((v,i)=><div key={i}>{f.labels[i]} · {formatted(f,v)}</div>)}
      </div>}
    </div>
    <details><summary>{text.general.chartData}</summary>
      <Grid headers={[f.axis,...f.labels]} rows={f.samples.map(p=>[number(p.x),...p.values.map(v=>formatted(f,v))])}/>
    </details>
  </div>
}

export function Evolution({ s, horizon: fixed, count }: { s: Session; horizon?: number; count?: number }) {
  const [chosen,setChosen] = useState(6)
  const horizon = fixed ?? chosen
  const [scores,vc,risks] = longitudinal(s,horizon,count)
  return <section className="card">
    <div className="between">
      <h2>{text.pro.evolutionTitle}</h2>
      {!fixed && <div className="horizon-picker" role="group" aria-label={text.pro.horizon}>
        {months.map(m => <button type="button" key={m} aria-pressed={m === horizon}
          onClick={()=>setChosen(m)}>{m} {text.general.months}</button>)}
      </div>}
    </div>
    <div className="evolution-layout">
      <div><FigurePanel f={scores}/><FigurePanel f={vc}/></div>
      <div><FigurePanel f={risks}/><p className="muted">{text.pro.visitNote} {text.pro.sparse}</p></div>
    </div>
    {scores.samples.length === 1 && <p className="muted">{text.general.noTwoVisits}</p>}
    {s.predictions.slice(0,count).map((v,i)=>!v.aplica && <p key={i} className="warning">{s.names[i]} · {text.general.notApplicable}</p>)}
  </section>
}

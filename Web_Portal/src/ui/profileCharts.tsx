import { useContext, useState } from 'react'
import { months } from '@/content/portal'
import type { Prediction } from '@/engine'
import { measuredPercent, number, percent, probabilities } from '@/domain/display'
import { text } from '@/i18n/localized'
import { AccessiblePalette, accessibleColors } from './palette'
import { Grid } from './grid'

type Profile = { name: string; visits: Prediction[] }
type Pair = [Profile, Profile]
type Reading = (v: Prediction) => number | null

function Trend({ profiles, title, read, maximum, format }: {
  profiles: Pair; title: string; read: Reading; maximum: number; format: (n: number) => string
}) {
  const lines = profiles.map(({name,visits}) => ({
    name, points: visits.map(v => ({ day: v.dia - visits[0].dia, value: read(v) })),
  }))
  const days = [...new Set(lines.flatMap(l=>l.points.map(p=>p.day)))].sort((a,b)=>a-b)
  const end = days.at(-1)!
  const x = (day: number) => end ? 58 + 374*day/end : 245
  const y = (value: number) => 184 - 164*value/maximum
  const ticks = days.every((d,i)=>!i || x(d)-x(days[i-1]) > 36) ? days : [0,end/2,end]
  const display = (v: number|null) => v == null ? text.general.noValue : format(v)
  return <div className="profile-trend">
    <svg viewBox="0 0 460 239" role="img" aria-label={title} fontSize="14" fill="#435e70">
      {[0,1,2,3,4].map(t=>{
        const n = maximum*t/4
        return <g key={t}>
          <line x1="58" x2="432" y1={y(n)} y2={y(n)} stroke="#dbe4e8"/>
          <text x="50" y={y(n)+5} textAnchor="end">{format(n)}</text>
        </g>
      })}
      {ticks.map(d=><text key={d} x={x(d)} y="205" textAnchor="middle">{number(d)}</text>)}
      <text x="245" y="232" textAnchor="middle">{text.report.days}</text>
      {lines.map(({name,points},i)=><g key={name} fill={`var(--profile-${i})`}>
        {points.map(({day,value},j)=>{
          if(value == null) return null
          const prev = points[j-1]
          return <g key={day}>
            {prev?.value != null && <line x1={x(prev.day)} y1={y(prev.value)} x2={x(day)} y2={y(value)}
              stroke={`var(--profile-${i})`} strokeWidth="3" strokeDasharray={i ? '7 5' : undefined}/>}
          </g>
        })}
      </g>)}
      {lines.map(({name,points},i)=>points.map(({day,value})=>value != null &&
        <g key={name+day} transform={`translate(${x(day)} ${y(value)})`} fill={`var(--profile-${i})`}>
          <title>{name} · {text.general.day} {day} · {format(value)}</title>
          {i ? <rect x="-4" y="-4" width="8" height="8" stroke="white"/> : <circle r="6"/>}
        </g>))}
    </svg>
    {lines.map(({name,points},i)=><div key={name} className="profile-readings">
      <ProfileKey name={name} index={i}/>
      <span>{points.map(p=>display(p.value)).join(' → ')}</span>
    </div>)}
    <details><summary>{text.general.chartData}</summary>
      <Grid headers={[text.report.days,...lines.map(l=>l.name)]}
        rows={days.map(day=>[day,...lines.map(l=>{
          const point = l.points.find(p=>p.day===day)
          return point ? display(point.value) : '—'
        })])}/>
    </details>
  </div>
}

function ProfileKey({name,index}: {name:string; index:number}) {
  return <strong className="profile-key">
    <svg width="35" height="14" aria-hidden="true" color={`var(--profile-${index})`}>
      <path d="M0 7H35" stroke="currentColor" strokeWidth="3" strokeDasharray={index ? '6 4' : undefined}/>
      {index ? <rect x="13" y="3" width="8" height="8" fill="currentColor"/> : <circle cx="17" cy="7" r="5" fill="currentColor"/>}
    </svg>{name}
  </strong>
}

const scores = ['bulbar','respiratoria','motora'] as const
const maxima = { bulbar:12, respiratoria:8, motora:20 }

export function ProfileCharts({profiles}: {profiles:Pair}) {
  const accessible = useContext(AccessiblePalette)
  const [measure,setMeasure] = useState(0)
  const [event,setEvent] = useState(2)
  const [month,setMonth] = useState(6)
  const labels = [text.events.sin_evento,...text.pro.causes]
  const metrics = [
    { title:text.pro.vcTitle, read:(v:Prediction)=>v.visita_agregada.vc ?? null,
      maximum: Math.max(100,...profiles.flatMap(p=>p.visits.map(v=>Math.ceil((v.visita_agregada.vc??0)/20)*20))),
      format:measuredPercent },
    ...scores.map(key=>({title:text.labels[key]+' (0–'+maxima[key]+')',maximum:maxima[key],
      read:(v:Prediction)=>v.visita_agregada[key],format:number})),
  ]
  const last = profiles.map(p=>p.visits.at(-1)!)
  const colors = accessible ? [accessibleColors[2],accessibleColors[1]] : ['#1d527f','#187766']
  return <section className="card profile-charts" style={{'--profile-0':colors[0],'--profile-1':colors[1]} as React.CSSProperties}>
    <div className="between">
      <h2>{text.compare.trends}</h2>
      <div className="horizon-picker" role="group" aria-label={text.pro.horizon}>
        {months.map(m=><button type="button" key={m} aria-pressed={month===m} onClick={()=>setMonth(m)}>{m} {text.general.months}</button>)}
      </div>
    </div>
    <p className="muted">{text.compare.explanation}</p>
    <div className="profile-panels">
      <div>
        <label className="field">{text.compare.measured}
          <select value={measure} onChange={e=>setMeasure(+e.target.value)}>
            {metrics.map((metric,i)=><option key={i} value={i}>{metric.title}</option>)}
          </select>
        </label>
        <Trend profiles={profiles} {...metrics[measure]}/>
      </div>
      <div>
        <label className="field">{text.pro.estimateAt} {month} {text.general.months} {text.pro.byVisit}
          <select value={event} onChange={e=>setEvent(+e.target.value)}>
            {labels.map((label,i)=><option key={i} value={i}>{label}</option>)}
          </select>
        </label>
        <Trend profiles={profiles} title={labels[event]} read={v=>v.aplica ? probabilities(v,month)[event] : null}
          maximum={1} format={percent}/>
      </div>
    </div>
    {profiles.map(({name,visits})=>visits.length===1 && <p className="muted" key={name}>{name} · {text.compare.single}</p>)}
    <h3>{text.compare.latest} · {month} {text.general.months}</h3>
    <div className="row">{profiles.map((p,i)=><ProfileKey key={p.name} index={i} name={p.name+' · '+text.general.day+' '+last[i].dia}/>)}</div>
    {last.map((v,i)=>!v.aplica && <p key={i} className="notice">{profiles[i].name} · {text.general.notApplicable}</p>)}
    {last.some(v=>v.aplica) && labels.map((label,k)=><div key={label} className="profile-bars">
      <strong>{label}</strong>
      <div>{last.map((v,i)=>{
        if (!v.aplica) return null
        const value = probabilities(v,month)[k]
        return <div key={i} className="profile-bar">
          <span>{profiles[i].name}</span>
          <div aria-hidden="true"><div style={{width:value*100+'%',backgroundColor:colors[i]}}/></div>
          <b>{percent(value)}</b>
        </div>
      })}</div>
    </div>)}
  </section>
}

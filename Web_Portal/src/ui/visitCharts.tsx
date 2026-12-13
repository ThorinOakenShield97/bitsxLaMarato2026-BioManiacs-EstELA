import { useState } from 'react'
import { months } from '@/content/portal'
import { measuredPercent, number, percent, probabilities, type Valid } from '@/domain/display'
import type { Prediction } from '@/engine'
import { text } from '@/i18n/localized'

function signed(value: number, precision = 3) {
  const magnitude = Number(Math.abs(value).toFixed(precision))
  return (magnitude === 0 ? '' : value > 0 ? '+' : '−') + number(magnitude)
}

export function MeasurementChanges({ first, last }: { first: Prediction; last: Prediction }) {
  const a = first.variables_derivadas, b = last.variables_derivadas
  const limits = { bulbar: 12, respiratoria: 8, motora: 20, vc: 100, cambio_peso: 30 }
  const metrics = ['bulbar','respiratoria','motora','vc','cambio_peso'] as const
  return <div className="visit-chart">
    <div className="row visit-legend">
      <span><i className="visit-start"/>{text.change.fromVisit} · {text.general.day} {first.dia}</span>
      <span><i className="visit-end"/>{text.change.toVisit} · {text.general.day} {last.dia}</span>
    </div>
    {metrics.map(key=>{
      const start = a[key], end = b[key]
      const isPercent = key === 'vc' || key === 'cambio_peso'
      const formatValue = isPercent ? measuredPercent : number
      const low = Math.min(key === 'cambio_peso' ? -limits[key] : 0,start ?? 0,end ?? 0)
      const high = Math.max(limits[key],start ?? 0,end ?? 0)
      const position = (v:number) => (v-low)/(high-low)*100
      const format = (v:number|null) => v == null ? text.general.noValue : formatValue(v)
      return <div key={key} className="visit-chart-row">
        <div><strong>{text.labels[key]}</strong>
          <div>{format(start)} → {format(end)}</div>
        </div>
        <div aria-hidden="true">
          <div className="visit-track">
            {low < 0 && <i className="visit-zero" style={{left:position(0)+'%'}}/>}
            {start != null && end != null && <i className="visit-link" style={{
              left:position(Math.min(start,end))+'%',width:Math.abs(position(start)-position(end))+'%'
            }}/>}
            {start != null && <i className="visit-start" style={{left:position(start)+'%'}}/>}
            {end != null && <i className="visit-end" style={{left:position(end)+'%'}}/>}
          </div>
          <div className="visit-axis"><span>{formatValue(low)}</span>{low < 0 && <span>0</span>}<span>{formatValue(high)}</span></div>
        </div>
        <strong className="visit-delta">{start == null || end == null ? '—' :
          signed(end-start)+' '+(isPercent ? 'pp' : text.change.points)}</strong>
      </div>
    })}
    <p className="muted">{text.change.scales}</p>
  </div>
}

export function ProbabilityChanges({first,last}: {first: Valid; last: Valid}) {
  const [month, setMonth] = useState(6)
  const a = probabilities(first,month), b = probabilities(last,month)
  const differences = b.map((value,i)=>(value-a[i])*100)
  const limit = Math.max(5,Math.ceil(Math.max(...differences.map(Math.abs))/5)*5)
  return <div className="visit-chart">
    <div className="between">
      <strong>{text.change.delta}</strong>
      <div className="horizon-picker" role="group" aria-label={text.pro.horizon}>
        {months.map(m=><button type="button" key={m} aria-pressed={month===m}
          onClick={()=>setMonth(m)}>{m} {text.general.months}</button>)}
      </div>
    </div>
    <p className="muted">{text.change.forecasts}</p>
    <div aria-live="polite">
      {[text.events.sin_evento,...text.pro.causes].map((label,i)=>{
        const delta = differences[i]
        return <div key={label} className="visit-chart-row">
          <div><strong>{label}</strong><div>{percent(a[i])} → {percent(b[i])}</div></div>
          <div className="visit-bars" aria-hidden="true">
            <i style={{left:(50+Math.min(0,delta)*50/limit)+'%',width:Math.abs(delta)*50/limit+'%',
              background:delta<0 ? 'var(--visit-a)' : 'var(--visit-b)'}}/>
          </div>
          <strong className="visit-delta">{signed(delta,1)} pp</strong>
        </div>
      })}
      <div className="visit-chart-row visit-range" aria-hidden="true">
        <div className="visit-axis"><span>−{limit} pp</span><span>0</span><span>+{limit} pp</span></div>
      </div>
    </div>
  </div>
}

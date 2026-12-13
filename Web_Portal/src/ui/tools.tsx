import { useState } from 'react'
import { demos, months } from '@/content/portal'
import { number, percent, probabilities } from '@/domain/display'
import { predictAllVisits, type Prediction } from '@/engine'
import type { Session } from '@/state/session'
import { exported, text } from '@/i18n/localized'
import { MeasurementChanges, ProbabilityChanges } from './visitCharts'
import { ProfileCharts } from './profileCharts'
import { Grid } from './grid'

const featureKeys = ['edad','meses_inicio','bulbar','respiratoria','motora','vc','cambio_peso'] as const
function valid(p: Prediction | undefined) { return p?.aplica ? p : null }
function value(p: Prediction, key: typeof featureKeys[number]) {
  const result = p.variables_derivadas[key]
  return result == null ? text.general.noValue : number(result)
}
function visitOptions(s: Session, min=0, max=s.predictions.length-1) {
  return s.predictions.map((_, i) => <option disabled={i<min || i>max} value={i} key={i}>{s.names[i]}</option>)
}

export function Changes({ s }: { s: Session }) {
  const [from, setFrom] = useState(0)
  const [to, setTo] = useState(Math.max(1, s.predictions.length - 1))
  if (s.predictions.length < 2) return <section className="card"><p>{text.change.requireTwo}</p></section>
  const first = s.predictions[from]
  const last = s.predictions[to]
  const firstValid = valid(first), lastValid = valid(last)
  return <div className="stack">
    <p className="notice">{text.change.caution}</p>
    <section className="card">
      <div className="fields visit-selectors">
        <label className="field">{text.change.fromVisit}<select value={from} onChange={e => setFrom(+e.target.value)}>{visitOptions(s,0,to-1)}</select></label>
        <label className="field">{text.change.toVisit}<select value={to} onChange={e => setTo(+e.target.value)}>{visitOptions(s,from+1)}</select></label>
      </div>
    </section>
    <section className="card"><h2>{text.change.title}</h2>
      <MeasurementChanges first={first} last={last}/>
      <details><summary>{text.change.allValues}</summary>
      <Grid headers={[text.change.variable,text.change.first,text.change.last,text.change.difference]}
        rows={featureKeys.map(key => {
          const a = first.variables_derivadas[key], b = last.variables_derivadas[key]
          return [text.labels[key], value(first,key), value(last,key), a == null || b == null ? text.general.noValue : number(b-a)]
        })}/>
      </details>
    </section>
    <section className="card"><h2>{text.change.probabilities}</h2>
      {!firstValid || !lastValid ? <p className="notice">{text.change.need}</p> : <>
        <ProbabilityChanges first={firstValid} last={lastValid}/>
        <details><summary>{text.change.allMonths}</summary>
        <Grid
        headers={[text.pro.cause, ...months.map(m => `${m} ${text.general.months} · ${text.change.first}`),
          ...months.map(m => `${m} ${text.general.months} · ${text.change.last}`)]}
        rows={s.model.categorias.map((key,i) => [text.events[key],
          ...months.map(month => percent(probabilities(firstValid,month)[i])),
          ...months.map(month => percent(probabilities(lastValid,month)[i]))])}/>
        </details>
      </>
      }
    </section>
  </div>
}

export function Comparison({ s }: { s: Session }) {
  return s.demo ? <DemoComparison s={s}/> : <VisitComparison s={s}/>
}

function DemoComparison({ s }: { s: Session }) {
  const [selected,setSelected] = useState(demos.find(d=>d !== s.demo)!)
  const other = selected === s.demo ? demos.find(d=>d!==s.demo)! : selected
  const a = s.predictions.at(-1)!
  const otherVisits = predictAllVisits(s.model,other)
  const b = otherVisits.at(-1)!
  return <div className="stack">
    <section className="card">
      <h2>{s.demo!.alias} · {other.alias}</h2>
      <div className="fields">
      <label className="field">{text.compare.activeProfile}
        <select value={s.demo!.id} onChange={e=>s.choose(demos.find(d=>d.id===e.target.value)!)}>
          {demos.filter(d=>d!==other).map(d=><option key={d.id} value={d.id}>{exported(d.descripcion)}</option>)}
        </select>
      </label>
      <label className="field">{text.compare.otherProfile}
        <select value={other.id} onChange={e=>setSelected(demos.find(d=>d.id===e.target.value)!)}>
          {demos.filter(d=>d!==s.demo).map(d=><option key={d.id} value={d.id}>{exported(d.descripcion)}</option>)}
        </select>
      </label>
      </div>
    </section>
    <ProfileCharts profiles={[{name:s.demo!.alias,visits:s.predictions},{name:other.alias,visits:otherVisits}]}/>
    <section className="card">
      <h2>{text.pro.demoCompare}</h2>
      <Grid headers={[text.change.variable,s.demo!.alias,other.alias]}
        rows={featureKeys.map(k=>[text.labels[k],value(a,k),value(b,k)])}/>
    </section>
    {[a,b].map((v,index)=><section className="card" key={index}>
      <h2>{index ? other.alias : s.demo!.alias} · {text.general.day} {v.dia}</h2>
      {v.aplica ? <Grid headers={[text.pro.cause,...months.map(m=>m+' '+text.general.months)]}
        rows={s.model.categorias.map((k,i)=>[text.events[k],...months.map(m=>percent(probabilities(v,m)[i]))])}/>
        : <p>{text.general.notApplicable}</p>}
    </section>)}
  </div>
}

function VisitComparison({ s }: { s: Session }) {
  const [left, setLeft] = useState(0)
  const [right, setRight] = useState(Math.max(1,s.predictions.length - 1))
  if (s.predictions.length < 2) return <section className="card"><p>{text.compare.requireTwo}</p></section>
  const a = valid(s.predictions[left]), b = valid(s.predictions[right])
  return <div className="stack">
    <p className="notice">{text.compare.caution}</p>
    <section className="card"><div className="fields">
      <label className="field">{text.compare.first}<select value={left} onChange={e => setLeft(+e.target.value)}>{visitOptions(s)}</select></label>
      <label className="field">{text.compare.second}<select value={right} onChange={e => setRight(+e.target.value)}>{visitOptions(s)}</select></label>
    </div></section>
    {!a || !b ? <section className="card"><p>{text.general.unavailable}</p></section>
      : <section className="card"><h2>{text.compare.horizon}</h2>
        <Grid headers={[text.pro.cause,...months.map(m => `${m} ${text.general.months}`)]}
          rows={s.model.categorias.map((key,i) => [text.events[key],
            ...months.map(m => `${percent(probabilities(a,m)[i])} / ${percent(probabilities(b,m)[i])}`)])}/>
        <p className="muted">{s.names[left]} / {s.names[right]}. {text.compare.cellNote}</p>
      </section>}
  </div>
}

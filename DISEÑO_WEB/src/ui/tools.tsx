import { useState } from 'react'
import { months } from '@/content/portal'
import { number, percent, probabilities } from '@/domain/display'
import type { Prediction } from '@/engine'
import type { Session } from '@/state/session'
import { text } from '@/i18n/localized'
import { Grid } from './grid'

const featureKeys = ['edad','meses_inicio','bulbar','respiratoria','motora','vc','cambio_peso'] as const
function valid(p: Prediction | undefined) { return p?.aplica ? p : null }
function value(p: Prediction, key: typeof featureKeys[number]) {
  const result = p.variables_derivadas[key]
  return result == null ? text.general.noValue : number(result)
}
function visitOptions(s: Session) {
  return s.predictions.map((_, i) => <option value={i} key={i}>{text.general.visit} {i + 1} · {s.names[i]}</option>)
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
      <div className="fields">
        <label className="field">{text.change.fromVisit}<select value={from} onChange={e => setFrom(+e.target.value)}>{visitOptions(s)}</select></label>
        <label className="field">{text.change.toVisit}<select value={to} onChange={e => setTo(+e.target.value)}>{visitOptions(s)}</select></label>
      </div>
    </section>
    <section className="card"><h2>{text.change.title}</h2>
      <Grid headers={[text.change.variable,text.change.first,text.change.last,text.change.difference]}
        rows={featureKeys.map(key => {
          const a = first.variables_derivadas[key], b = last.variables_derivadas[key]
          return [text.labels[key], value(first,key), value(last,key), a == null || b == null ? text.general.noValue : number(b-a)]
        })}/>
    </section>
    <section className="card"><h2>{text.change.probabilities}</h2>
      {!firstValid || !lastValid ? <p>{text.general.unavailable}</p> : <Grid
        headers={[text.pro.cause, ...months.map(m => `${m} ${text.general.months} · ${text.change.first}`),
          ...months.map(m => `${m} ${text.general.months} · ${text.change.last}`)]}
        rows={s.model.categorias.map((key,i) => [text.events[key],
          ...months.map(month => percent(probabilities(firstValid,month)[i])),
          ...months.map(month => percent(probabilities(lastValid,month)[i]))])}/>
      }
    </section>
  </div>
}

export function Comparison({ s }: { s: Session }) {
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

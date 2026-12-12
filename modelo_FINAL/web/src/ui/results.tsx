import { useId, useState } from 'react'
import { contributions, type Cause } from '@/engine'
import { benefit, months, familyMonths, finalMonth, limitaciones, avisos } from '@/content/portal'
import { allocate, frequency, percent, probabilities, familyAction, number, type Valid } from '@/domain/display'
import type { Session } from '@/state/session'
import { Curves, color } from './charts'
import { label, VisitPicker, Warnings } from './common'
import { Button } from './button'
import es from '@/i18n/es.json'
import i18n from '@/i18n'

const { general: g, pro, family } = es
function Indicator({ s, v }: { s: Session; v: Valid }) {
  const [invalid, setInvalid] = useState(false)
  const { low, high } = s.thresholds
  const p = v.p_respiracion_antes_o_a_la_vez[finalMonth - 1]
  const level = p >= high / 100 ? 2 : p >= low / 100 ? 1 : 0
  return <section className="card">
    <div className="indicator" data-level={level}>
      <h2>{pro.risk} · {finalMonth} {g.months}</h2>
      <p className="metric">{percent(p)}</p><p>{pro.levels[level]} · {low} % / {high} %</p>
    </div>
    <details><summary>{pro.thresholds}</summary>
      <form className="stack" onSubmit={e => {
        e.preventDefault()
        const data = new FormData(e.currentTarget)
        const lower = Number(data.get('low'))
        const upper = Number(data.get('high'))
        const valid = lower >= 0 && upper <= 100 && lower < upper
        setInvalid(!valid)
        if (valid) s.configure({ low: lower, high: upper })
      }}>
        <div className="fields">{(['low','high'] as const).map(key =>
          <label key={key} className="field">{pro[key]}<input required type="number" step="any" name={key}
            defaultValue={s.thresholds[key]} min="0" max="100"/></label>)}</div>
        {invalid && <p className="error" role="alert">{es.errors.threshold}</p>}
        <div className="row"><Button>{pro.apply}</Button><span className="muted">{pro.fixed}</span></div>
      </form>
    </details>
    {!!benefit.length && <p className="muted">{i18n.t('pro.benefit', {
      h: finalMonth, min: percent(benefit[0]), max: percent(benefit[benefit.length - 1]),
    })}</p>}
  </section>
}

function Professional({ s, v }: { s: Session; v: Valid }) {
  const causes = s.model.categorias.slice(1) as Cause[]
  const [cause, setCause] = useState(causes[0])
  const parts = contributions(s.model, v, cause, finalMonth).sort((a,b) => Math.abs(b.valor) - Math.abs(a.valor))
  return <>
    <Indicator s={s} v={v}/>
    <section className="card">
      <h2>{pro.table}</h2>
      <div className="scroll"><table>
        <thead><tr><th>{pro.cause}</th>{months.map(m => <th key={m}>{m} {g.months}</th>)}</tr></thead>
        <tbody>{s.model.categorias.map((key,i) => <tr key={key}><th>{es.events[key]}</th>
          {months.map(m => <td key={m}>{percent(probabilities(v, m)[i])}</td>)}</tr>)}
          <tr><th>{es.events.resp}</th>{months.map(m => <td key={m}>{percent(v.p_respiracion_antes_o_a_la_vez[m - 1])}</td>)}</tr>
        </tbody>
      </table></div>
      <p className="muted">{g.note}</p>
      <Warnings list={v.avisos}/>
    </section>
    <Curves s={s} v={v}/>
    <section className="card">
      <h2>{pro.contrib}</h2><p className="muted">{pro.why}</p>
      <label className="field">{pro.cause}<select value={cause} onChange={e => setCause(e.target.value as Cause)}>
        {causes.map(c => <option key={c} value={c}>{es.events[c]}</option>)}
      </select></label>
      <table><thead><tr><th>{pro.variable}</th><th>{pro.value}</th></tr></thead>
        <tbody>{parts.map(c => <tr key={c.variable}><td>{label(c.variable)}</td><td>{number(c.valor)}</td></tr>)}</tbody>
      </table>
    </section>
  </>
}

function phrase(p: number) {
  const n = frequency(p)
  return n === 0 ? family.rare : n === 1 ? family.one : i18n.t('family.frequency', { n })
}

function Pictogram({ values }: { values: number[] }) {
  const id = useId()
  const icons = allocate(values).flatMap((count,i) => Array<number>(count).fill(i))
  return <svg viewBox="0 0 200 240" className="pictogram" role="img" aria-label={family.chart}>
    <defs><g id={id}><circle cx="10" cy="4" r="3.1"/>
      <path d="M7 8h6q4 0 4 4v5h-3v-5h-1v11h-2.6v-6h-.8v6H7V12H6v5H3v-5q0-4 4-4Z"/></g></defs>
    {icons.map((c,i) => <use href={'#' + id} key={i} x={i%10*20} y={Math.floor(i/10)*24} fill={color(c)}/>)}
  </svg>
}

function Family({ v }: { v: Valid }) {
  return <div className="family stack">
    <p>{family.intro}</p><p>{family.explain}</p>
    {familyAction(v.p_respiracion_antes_o_a_la_vez[finalMonth - 1]) && <p className="notice">{family.action}</p>}
    {v.avisos.length > 0 && <p>{family.caution}</p>}
    {familyMonths.map(m => {
      const values = probabilities(v, m)
      return <section className="card" key={m}>
        <h2>{m} {g.months}</h2>
        <div className="columns">
          <Pictogram values={values}/>
          <ul className="stack">{values.map((p,i) => <li className="legend" key={i}>
            <span className="swatch" style={{ background: color(i) }}/>
            <span>{family.events[i]} · <strong>{phrase(p)}</strong></span>
          </li>)}</ul>
        </div>
        <p className="muted">{family.legend}</p>
        <p>{family.resp} · <strong>{phrase(v.p_respiracion_antes_o_a_la_vez[m - 1])}</strong></p>
      </section>
    })}
    <p>{g.note}</p><p>{limitaciones[0]}</p>
  </div>
}

export function Results({ s, personal }: { s: Session; personal: boolean }) {
  const v = s.current
  return <>
    <VisitPicker s={s}/>
    {!v.aplica ? <section className="card"><h2>{g.notApplicable}</h2>
      {personal ? <p>{avisos.no_aplica}</p> : <Warnings list={v.avisos}/>}</section>
      : personal ? <Family v={v}/> : <Professional v={v} s={s}/>}
  </>
}

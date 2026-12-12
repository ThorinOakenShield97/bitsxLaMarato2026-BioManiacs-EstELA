import { useState } from 'react'
import { explainChange, type Cause } from '@/engine'
import type { Session } from '@/state/session'
import { months, finalMonth } from '@/content/portal'
import { number, percent } from '@/domain/display'
import { label } from './common'
import { text } from '@/i18n/localized'

export function Changes({ s }: { s: Session }) {
  const valid = s.predictions.filter(v => v.aplica)
  const [from, setFrom] = useState(0)
  const [to, setTo] = useState(valid.length - 1)
  const [month, setMonth] = useState(finalMonth)
  const causes = s.model.categorias.slice(1) as Cause[]
  const [cause, setCause] = useState(causes[0])
  const a = valid[from], b = valid[to]
  const t = text.change
  if (!a || !b || from >= to) return <p className="notice">{t.need}</p>
  const delta = explainChange(s.model, a, b, cause, month)
  const ranked = Object.entries(delta.por_variable).sort((x,y) => Math.abs(y[1]) - Math.abs(x[1]))
  return <>
    <section className="card">
      <div className="fields">
        <label className="field">{t.from}<select value={from} onChange={e => setFrom(+e.target.value)}>
          {valid.map((v,i) => i < to && <option key={i} value={i}>{s.names[v.indice_visita]}</option>)}
        </select></label>
        <label className="field">{t.to}<select value={to} onChange={e => setTo(+e.target.value)}>
          {valid.map((v,i) => i > from && <option key={i} value={i}>{s.names[v.indice_visita]}</option>)}
        </select></label>
        <label className="field">{text.general.month}<select value={month} onChange={e => setMonth(+e.target.value)}>
          {months.map(m => <option key={m}>{m}</option>)}
        </select></label>
      </div>
      <div className="scroll" tabIndex={0} role="region" aria-label={text.access.data}><table><thead><tr><th>{text.pro.cause}</th><th>{s.names[a.indice_visita]}</th>
        <th>{s.names[b.indice_visita]}</th><th>{t.delta}</th></tr></thead>
        <tbody>{[...causes, 'resp' as const].map((c,i) => {
          const [x,y] = [a,b].map(v => c === 'resp' ? v.p_respiracion_antes_o_a_la_vez[month-1] : v.cif[month-1][i])
          return <tr key={c}><th>{text.events[c]}</th><td>{percent(x)}</td><td>{percent(y)}</td>
            <td>{number((y-x)*100)}</td></tr>
        })}</tbody></table></div>
    </section>
    <section className="card">
      <label className="field">{text.pro.cause}<select value={cause} onChange={e => setCause(e.target.value as Cause)}>
        {causes.map(c => <option key={c} value={c}>{text.events[c]}</option>)}
      </select></label>
      <h2>Δη · {number(delta.total)}</h2>
      <p>{ranked.length ? t.top + ' ' + label(ranked[0][0]) + ' (' + number(ranked[0][1]) + ').' : t.same}</p>
      <p className="muted">{t.note}</p>
      <table><thead><tr><th>{text.pro.variable}</th><th>{text.pro.value}</th></tr></thead>
        <tbody>{ranked.map(([k,x]) => <tr key={k}><th>{label(k)}</th><td>{number(x)}</td></tr>)}</tbody></table>
    </section>
  </>
}

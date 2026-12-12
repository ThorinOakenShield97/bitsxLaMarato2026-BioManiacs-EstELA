import { useState } from 'react'
import { predict, type Item, type Patient, type Visit } from '@/engine'
import type { Session } from '@/state/session'
import { finalMonth, months } from '@/content/portal'
import { percent, probabilities, type Valid } from '@/domain/display'
import { Button } from './button'
import { VisitPicker, Warnings } from './common'
import { text, scale } from '@/i18n/localized'

function Scenario({ s, patient, v }: { s: Session; patient: Patient; v: Valid }) {
  const [changes, set] = useState<Partial<Visit>>({})
  const [month, setMonth] = useState(finalMonth)
  const base = patient.registros.find(r => r.dia === v.dia)!
  const draft = { ...base, ...changes }
  const records = patient.registros.map(r => r === base ? draft : r)
  const other = predict(s.model, patient, records, s.index, s.center?.delta)
  const p = s.model.parametros
  const a = p.alsfrs
  const vc = p.capacidad_vital
  const t = text.profiles
  function slider(name: string, value: number, original: number, min: number, max: number, update: (x: number) => void, step = '1') {
    return <label key={name} className="field">{name} · {value} ({t.before} · {original})
      <input type="range" min={min} max={max} step={step} value={value} onChange={e => update(+e.target.value)}/>
    </label>
  }
  return <>
    <section className="card">
      <div className="between"><h2>{t.other}</h2><Button variant="ghost" onClick={() => set({})}>{text.general.reset}</Button></div>
      <p className="muted">{t.help}</p>
      <div className="columns">
        {draft.vc != null && slider(text.form.vc, draft.vc, base.vc!, vc.intento_min_pct, vc.intento_max_pct, x => set({...changes,vc:x}), 'any')}
        {draft.items ? scale.items.filter(i => [...a.items_bulbar,...a.items_respiratoria].some(q => q === i.codigo))
          .map(i => slider(i.titulo, draft.items![i.codigo as Item]!, base.items![i.codigo as Item]!, a.item_min, a.item_max,
            x => set({...changes, items:{...draft.items, [i.codigo]: x}}))) :
          (['bulbar','respiratoria'] as const).map(k => {
            const count = a[k === 'bulbar' ? 'items_bulbar' : 'items_respiratoria'].length
            return slider(text.form[k], draft[k]!, base[k]!, a.item_min * count, a.item_max * count,
              x => set({...changes, [k]: x, total: draft.total! + x - draft[k]!}))
          })}
      </div>
      {draft.items && <p className="muted">{scale.aviso}</p>}
    </section>
    <section className="card" aria-live="polite">
      <label className="field">{t.result}<select value={month} onChange={e => setMonth(+e.target.value)}>
        {months.map(m => <option key={m} value={m}>{m} {text.general.months}</option>)}
      </select></label>
      {other.aplica ? <div className="scroll" tabIndex={0} role="region" aria-label={text.access.data}><table>
        <thead><tr><th>{text.pro.cause}</th><th>{t.base}</th><th>{t.other}</th></tr></thead>
        <tbody>{[...s.model.categorias,'resp' as const].map((c,i) => <tr key={c}><th>{text.events[c]}</th>
          {[v,other].map((r,j) => <td key={j}>{percent(c === 'resp' ? r.p_respiracion_antes_o_a_la_vez[month-1] : probabilities(r,month)[i])}</td>)}
        </tr>)}</tbody>
      </table></div> : <h2>{text.general.notApplicable}</h2>}
      <Warnings list={other.avisos}/>
    </section>
  </>
}

export function Profiles({ s }: { s: Session }) {
  return <>
    <p className="notice sticky top-0 z-10">{text.profiles.note}</p>
    <VisitPicker s={s}/>
    {s.current.aplica && s.patient ? <Scenario key={s.index} s={s} patient={s.patient} v={s.current}/>
      : <Warnings list={s.current.avisos}/>}
  </>
}

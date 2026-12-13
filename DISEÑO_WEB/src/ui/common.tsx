import { Button } from './button'
import { text, avisos } from '@/i18n/localized'
import type { Page } from '@/features/pages'
import type { Session } from '@/state/session'
import type { Warning, Prediction } from '@/engine'

import { number } from '@/domain/display'

export function Link({ page, label: title }: { page: Page; label?: string }) {
  return <Button asChild><a href={'#' + page}>{title ?? text.pages[page]}</a></Button>
}
export function VisitPicker({ s }: { s: Session }) {
  return <label className="field">{text.general.visit}
    <select value={s.index} onChange={e => s.select(+e.target.value)}>
      {s.names.map((name,i) => {
        const label = s.demo
          ? text.general.visitDay.replace('{{visit}}', String(i + 1))
            .replace('{{day}}', number(s.predictions[i].dia))
          : text.general.visitDate.replace('{{visit}}', String(i + 1)).replace('{{date}}', name)
        return <option key={i} value={i}>{label}</option>
      })}
    </select>
  </label>
}
export function label(key: string): string {
  if (key.endsWith('_ausente')) return text.pro.absent + ' ' + label(key.replace('_ausente',''))
  return text.labels[key as keyof typeof text.labels] ?? key
}
export function Warnings({ list }: { list: Warning[] }) {
  return <section className="stack">
    <h3>{text.general.warnings}</h3>
    {!list.length && <p className="muted">{text.general.noWarnings}</p>}
    {list.map((w, i) => <p key={i} className="warning">
      {'variable' in w && w.variable && <strong>{label(w.variable)}. </strong>}{avisos[w.codigo]}
      {w.codigo === 'fuera_rango' && <> {number(w.valor)} · {text.general.range} {number(w.minimo)}–{number(w.maximo)}</>}
    </p>)}
  </section>
}
export function Derived({ v }: { v: Prediction }) {
  const d = v.variables_derivadas
  return <section className="card">
    <h2>{text.general.derived}</h2>
    <dl className="fields">{(['edad','meses_inicio','bulbar','respiratoria','motora','vc','cambio_peso'] as const)
      .map(key => <div key={key}><dt className="muted">{label(key)}</dt>
        <dd className="strong">{d[key] == null ? text.general.noValue : number(d[key])} {key === 'vc' && d.vc_tipo}</dd></div>)}</dl>
    <Warnings list={v.avisos}/>
  </section>
}
export function Quality({ s }: { s: Session }) {
  return <div className="stack"><section className="card">
    <h2>{text.general.dataStatus}</h2>
    <div className="scroll"><table>
      <thead><tr><th>{text.general.visit}</th>{s.quality.map((_,i) => <th key={i}>{s.names[i]}</th>)}</tr></thead>
      <tbody>{s.model.metadata.variables.map(({id}) => <tr key={id}><th>{label(id)}</th>
        {s.quality.map((q,i) => <td key={i}>{q.variables_derivadas[id] == null
          ? text.general.noValue : number(q.variables_derivadas[id])}</td>)}</tr>)}</tbody>
    </table></div>
  </section>{s.quality.map((q,i) => <section key={i} className="card">
    <h2>{s.names[i]}</h2>
    {!q.aplica && <strong>{text.general.notApplicable}</strong>}
    <p>{text.general.missing} · {q.ausentes.map(label).join(', ') || text.general.none}</p>
    <p>{text.general.imputed} · {q.imputadas.map(label).join(', ') || text.general.none}</p>
    <Warnings list={q.avisos}/>
  </section>)}</div>
}

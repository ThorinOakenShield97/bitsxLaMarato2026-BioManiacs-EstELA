import { Button } from './button'
import es from '@/i18n/es.json'
import type { Page } from '@/features/pages'
import type { Session } from '@/state/session'
import type { Warning, Prediction } from '@/engine'
import { avisos } from '@/content/portal'
import { number } from '@/domain/display'

const g = es.general
export function Link({ page }: { page: Page }) {
  return <Button asChild><a href={'#' + page}>{es.pages[page]}</a></Button>
}
export function VisitPicker({ s }: { s: Session }) {
  return <label className="field">{g.visit}
    <select value={s.index} onChange={e => s.select(+e.target.value)}>
      {s.names.map((name,i) => <option key={i} value={i}>{name}</option>)}
    </select>
  </label>
}
export function label(key: string): string {
  if (key.endsWith('_ausente')) return es.pro.absent + ' ' + label(key.replace('_ausente',''))
  return es.labels[key as keyof typeof es.labels] ?? key
}
export function Warnings({ list }: { list: Warning[] }) {
  return <section className="stack">
    <h3>{g.warnings}</h3>
    {!list.length && <p className="muted">{g.noWarnings}</p>}
    {list.map((w, i) => <p key={i} className="warning">
      {'variable' in w && <strong>{label(w.variable)}. </strong>}{avisos[w.codigo]}
      {w.codigo === 'fuera_rango' && <> {number(w.valor)} · {g.range} {number(w.p1)}–{number(w.p99)}</>}
    </p>)}
  </section>
}
export function Derived({ v }: { v: Prediction }) {
  const d = v.variables_derivadas
  return <section className="card">
    <h2>{g.derived}</h2>
    <dl className="fields">{(['bulbar','respiratoria','dfs','vc','pend_vc','pend_bulbar','peso_pct_cambio','meses_desde_inicio'] as const)
      .map(key => <div key={key}><dt className="muted">{label(key)}</dt>
        <dd className="strong">{d[key] == null ? g.noValue : number(d[key])} {key === 'vc' && d.vc_tipo}</dd></div>)}</dl>
    <Warnings list={v.avisos}/>
  </section>
}
export function Quality({ s }: { s: Session }) {
  return <>{s.quality.map((q,i) => <section key={i} className="card">
    <h2>{g.visit} · {s.names[i]}</h2>
    {!q.aplica && <strong>{g.notApplicable}</strong>}
    <p>{g.missing} · {q.ausentes.map(label).join(', ') || g.none}</p>
    <p>{g.imputed} · {q.imputadas.map(label).join(', ') || g.none}</p>
    <Warnings list={q.avisos}/>
  </section>)}</>
}

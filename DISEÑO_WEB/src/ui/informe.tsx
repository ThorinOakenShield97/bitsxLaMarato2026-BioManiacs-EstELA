import type { Session } from '@/state/session'
import { months } from '@/content/portal'
import { percent, probabilities } from '@/domain/display'
import { text, limitaciones } from '@/i18n/localized'
import { Derived, VisitPicker } from './common'
import { Grid } from './grid'
import { Button } from './button'
import { Family } from './results'

export function Report({ s }: { s: Session }) {
  const v = s.current
  if (!v) return <p>{text.general.empty}</p>
  const patient = s.patient!
  const raw = patient.registros[s.index]
  const values = [
    [text.form.age, patient.edad],
    [text.form.monthsStart, patient.meses_inicio_primera],
    [text.general.day, Math.round(v.dia)],
    [text.labels.bulbar, raw.bulbar],
    [text.labels.respiratoria, raw.respiratoria],
    [text.labels.motora, raw.motora],
  ] as const
  return <>
    <div className="card print:hidden"><VisitPicker s={s}/><p>{text.report.review}</p>
      <Button onClick={() => window.print()}>{text.report.print}</Button></div>
    <article className="stack report">
      <h2>{text.report.title} · {s.names[s.index]} {s.demo && ' · ' + text.general.synthetic}</h2>
      <p>{text.footer}</p>
      <section className="card"><dl className="fields">
        {values.map(([key, value]) => <div key={key}><dt className="muted">{key}</dt>
          <dd>{value ?? text.general.noValue}</dd></div>)}
      </dl></section>
      <Derived v={v}/>
      {v.aplica ? <>
        <section className="card"><h2>{text.pro.table}</h2>
          <Grid headers={[text.pro.cause, ...months.map(m => `${m} ${text.general.months}`)]}
            rows={[...s.model.categorias, 'resp' as const].map((cause, index) => [text.events[cause],
              ...months.map(month => percent(cause === 'resp' ? v.p_respiracion_antes_o_a_la_vez[month - 1]
                : probabilities(v, month)[index]))])}/>
        </section>
        <Family v={v} s={s}/>
      </> : <section className="card"><h2>{text.general.notApplicable}</h2></section>}
      <section className="card"><h2>{text.general.limits}</h2>
        {limitaciones.map(item => <p key={item}>{item}</p>)}
        <p className="break-all">{s.model.nombre} · {s.model.version} · SHA-256 {s.model.sha256}</p>
      </section>
    </article>
  </>
}

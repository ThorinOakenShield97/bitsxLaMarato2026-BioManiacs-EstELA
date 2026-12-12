import { centerLabel } from './center'
import i18n from '@/i18n'
import type { Session } from '@/state/session'
import { months } from '@/content/portal'
import { percent, probabilities } from '@/domain/display'
import { Derived, VisitPicker, label } from './common'
import { Grid } from './grid'
import { Button } from './button'
import { Family } from './results'
import { text, limitaciones, scale } from '@/i18n/localized'

export function Report({ s }: { s: Session }) {
  const patient = s.patient!
  const v = s.current
  const visit = v.visita_agregada
  const raw = patient.registros.find(r => r.dia === v.dia)!
  const quality = s.quality[s.index]
  const { general:g, report:t, form:f } = text
  const rawItems = raw.items
  const completeItems = rawItems != null && scale.items.every(item => Reflect.get(rawItems, item.codigo) != null)
  const values = [
    ...(!s.demo && s.rows[0].months_start ? [[f.monthsStart,s.rows[0].months_start + ' ' + g.months]] : []),
    [f.age,patient.edad],[f.sex,patient.sexo && f[patient.sexo]],
    [f.onset,patient.inicio && f[patient.inicio === 'limb and bulbar' ? 'bulbar' : patient.inicio]],
    [t.days,v.dia],[t.source,visit.autoinforme ? f.autoinforme : t.clinical],
    [f.total,visit.total],[f.vc,raw.vc == null ? null : raw.vc + ' ' + raw.vc_tipo],
    [f.weight,raw.peso == null ? null : raw.peso + ' ' + raw.peso_unidad],
    [f.gastrostomia,visit.evt_gastro ? t.yes : t.no],[f.vni,visit.evt_vni ? t.yes : t.no],
  ]
  return <>
    <div className="card print:hidden">
      <VisitPicker s={s}/><p>{t.review}</p>
      <Button onClick={() => window.print()}>{t.print}</Button>
    </div>

    <article className="stack report">
      {i18n.language === "ca" && <p className="hidden print:block">{text.review}</p>}
      <h2>{t.title} · {s.names[s.index]} {s.demo && ' · ' + g.synthetic}</h2>
      <p>{text.footer}</p><p>{centerLabel(s)}</p>
      <section className="card">
        <dl className="fields">{values.map(([k,x]) => <div key={k}><dt className="muted">{k}</dt><dd>{x ?? g.noValue}</dd></div>)}</dl>
        {completeItems && <><p>{scale.items.map(item => item.titulo + ' · ' + (Reflect.get(visit.items,item.codigo) ?? g.noValue)).join(' / ')}</p>
          <p className="muted">{scale.aviso}</p></>}
      </section>
      <Derived v={v}/>
      <section className="card"><h2>{text.pages.calidad}</h2>
        <p>{g.missing} · {quality.ausentes.map(label).join(', ') || g.none}</p>
        <p>{g.imputed} · {quality.imputadas.map(label).join(', ') || g.none}</p>
      </section>
      {v.aplica ? <>
        <section className="card"><h2>{text.pro.table}</h2>
          <Grid headers={[text.pro.cause,...months.map(m => m + ' ' + g.months)]}
            rows={[...s.model.categorias,'resp' as const].map((c,i) => [text.events[c], ...months.map(m =>
              percent(c === 'resp' ? v.p_respiracion_antes_o_a_la_vez[m-1] : probabilities(v,m)[i]))])}/>
        </section>
        <Family v={v} s={s}/>
      </> : <h2>{g.notApplicable}</h2>}
      <section className="card"><h2>{g.limits}</h2>
        <p className="notice">{text.science.recal}</p>
        {limitaciones.map(text => <p key={text}>{text}</p>)}
        <p className="break-all">{g.model} {s.model.version} · SHA-256 {s.model.sha256}</p>
      </section>
    </article>
  </>
}

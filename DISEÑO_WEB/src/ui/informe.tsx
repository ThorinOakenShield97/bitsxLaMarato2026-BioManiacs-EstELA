import type { Session } from '@/state/session'
import { months } from '@/content/portal'
import { number, percent, probabilities } from '@/domain/display'
import { text, limitaciones } from '@/i18n/localized'
import i18n from '@/i18n'
import { Derived, VisitPicker } from './common'
import { Grid } from './grid'
import { Button } from './button'
import { Family } from './results'
import { Download } from 'lucide-react'

function escapeHtml(value: unknown) {
  return String(value ?? '').replace(/[&<>"']/g, char => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[char]!)
}

function createReport(s: Session) {
  const v = s.current!
  const rows: [string, string][] = [
    [text.form.age, String(s.patient?.edad ?? text.general.noValue)],
    [text.form.monthsStart, String(s.patient?.meses_inicio_primera ?? text.general.noValue)],
    [text.general.visit, s.names[s.index]],
    [text.general.day, number(v.dia)],
    ...(['edad','meses_inicio','bulbar','respiratoria','motora','vc','cambio_peso'] as const)
      .map(key => [text.labels[key], v.variables_derivadas[key] == null ? text.general.noValue : number(v.variables_derivadas[key]!)] as [string,string]),
  ]
  const information = rows.map(([key,value]) => `<tr><th>${escapeHtml(key)}</th><td>${escapeHtml(value)}</td></tr>`).join('')
  const probabilitiesTable = v.aplica ? `<h2>${escapeHtml(text.pro.horizonTable)}</h2><table><thead><tr><th>${escapeHtml(text.pro.cause)}</th>${months.map(m => `<th>${m} ${escapeHtml(text.general.months)}</th>`).join('')}</tr></thead><tbody>${s.model.categorias.map((cause,i) => `<tr><th>${escapeHtml(text.events[cause])}</th>${months.map(m => `<td>${escapeHtml(percent(probabilities(v,m)[i]))}</td>`).join('')}</tr>`).join('')}</tbody></table>`
    : `<p>${escapeHtml(text.general.notApplicable)}</p>`
  const limits = limitaciones.map(line => `<li>${escapeHtml(line)}</li>`).join('')
  return `<!doctype html><html lang="${i18n.language.startsWith('ca') ? 'ca' : 'es'}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${escapeHtml(text.report.title)}</title><style>body{font:16px/1.55 system-ui,sans-serif;max-width:980px;margin:32px auto;padding:0 20px;color:#213b50;background:#f2f6f7}h1,h2{color:#1e3e58}section{margin:18px 0;padding:20px;border:1px solid #dce5e8;border-radius:16px;background:white}table{border-collapse:collapse;width:100%;margin-top:12px}th,td{text-align:left;padding:10px;border-bottom:1px solid #e1e8ea}th{background:#f7f9fa}.notice{padding:14px;border-radius:10px;background:#edf5f2;color:#46635f}small{color:#667c87}@media print{body{margin:0;background:white}section{break-inside:avoid}}</style><body><h1>${escapeHtml(text.report.title)} · ${escapeHtml(s.names[s.index])}</h1><p class="notice">${escapeHtml(text.general.scope)}</p><section><h2>${escapeHtml(text.general.dataStatus)}</h2><table>${information}</table></section><section>${probabilitiesTable}</section><section><h2>${escapeHtml(text.general.limits)}</h2><ul>${limits}</ul><small>${escapeHtml(s.model.nombre)} · ${escapeHtml(s.model.version)} · SHA-256 ${escapeHtml(s.model.sha256)}</small></section></body></html>`
}

function downloadReport(s: Session) {
  const file = new Blob([createReport(s)], { type: 'text/html;charset=utf-8' })
  const url = URL.createObjectURL(file)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `informe-ela-${s.index + 1}.html`
  document.body.append(anchor)
  anchor.click()
  anchor.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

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
      <div className="row">
        <Button onClick={() => window.print()}>{text.report.print}</Button>
        <Button variant="ghost" onClick={() => downloadReport(s)}><Download size={17} aria-hidden="true"/>{text.report.downloadHtml}</Button>
      </div></div>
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

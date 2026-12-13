import { CenterComparison } from './center'
import { useId, useState } from 'react'
import { contributions, type Cause } from '@/engine'
import { benefit, months, finalMonth } from '@/content/portal'
import { perf } from '@/content/science'
import { allocate, frequency, percent, probabilities, familyAction, number, type Valid } from '@/domain/display'
import type { Session } from '@/state/session'
import { Curves, color, Plot } from './charts'
import { label, VisitPicker, Warnings } from './common'
import { Button } from './button'
import { text, limitaciones, avisos } from '@/i18n/localized'
import i18n from '@/i18n'


function Indicator({ s, v }: { s: Session; v: Valid }) {
  const [invalid, setInvalid] = useState(false)
  const { low, high } = s.thresholds
  const p = v.p_respiracion_antes_o_a_la_vez[finalMonth - 1]
  const level = p >= high / 100 ? 2 : p >= low / 100 ? 1 : 0
  return <section className="card">
    <div className="indicator" aria-live="polite" data-level={level}>
      <h2>{text.pro.risk} · {finalMonth} {text.general.months}</h2>
      <p className="metric">{percent(p)}</p><p>{text.pro.levels[level]} · {low} % / {high} %</p>
    </div>
    <details><summary>{text.pro.thresholds}</summary>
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
          <label key={key} className="field">{text.pro[key]}<input required type="number" step="any" name={key}
            defaultValue={s.thresholds[key]} min="0" max="100"/></label>)}</div>
        {invalid && <p className="error" role="alert">{text.errors.threshold}</p>}
        <div className="row"><Button>{text.pro.apply}</Button><span className="muted">{text.pro.fixed}</span></div>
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
  const respiratoryPerformance = perf.primera_visita.filter(row =>
    row.causa === 'respiracion_antes_o_a_la_vez' && [6, 12].includes(row.H))
  return <>
    <Indicator s={s} v={v}/>
    <DataStatus s={s} v={v}/>
    <details className="card professional-detail">
      <summary>{text.pro.table}</summary>
      <div className="professional-detail-content">
        <div className="scroll" tabIndex={0} role="region" aria-label={text.access.data}><table>
          <thead><tr><th>{text.pro.cause}</th>{months.map(m => <th key={m}>{m} {text.general.months}</th>)}</tr></thead>
          <tbody>{s.model.categorias.map((key,i) => <tr key={key}><th>{text.events[key]}</th>
            {months.map(m => <td key={m}>{percent(probabilities(v, m)[i])}</td>)}</tr>)}
            <tr><th>{text.events.resp}</th>{months.map(m => <td key={m}>{percent(v.p_respiracion_antes_o_a_la_vez[m - 1])}</td>)}</tr>
          </tbody>
        </table></div>
        <p className="muted">{text.general.note}</p>
      </div>
    </details>
    <details className="card professional-detail">
      <summary>{text.pro.curves}</summary>
      <div className="professional-detail-content"><Curves s={s} v={v} plain/></div>
    </details>
    <details className="card professional-detail">
      <summary>{text.pro.contrib}</summary>
      <div className="stack professional-detail-content">
        <p className="muted">{text.pro.why}</p>
        <label className="field">{text.pro.cause}<select value={cause} onChange={e => setCause(e.target.value as Cause)}>
          {causes.map(c => <option key={c} value={c}>{text.events[c]}</option>)}
        </select></label>
        <table><thead><tr><th>{text.pro.variable}</th><th>{text.pro.value}</th></tr></thead>
          <tbody>{parts.map(c => <tr key={c.variable}><td>{label(c.variable)}</td><td>{number(c.valor)}</td></tr>)}</tbody>
        </table>
      </div>
    </details>
    <details className="card">
      <summary>{text.pro.modelInfoTitle}</summary>
      <div className="stack">
        <p>{text.pro.modelInfoMethod}</p>
        <p>{text.pro.modelInfoValidation} · {perf.nota}</p>
        <div className="scroll" tabIndex={0} role="region" aria-label={text.pro.modelInfoTable}>
          <table>
            <thead><tr>
              <th>{text.general.month}</th><th>{text.pro.modelInfoAuc}</th>
              <th>{text.pro.modelInfoCalibration}</th><th>{text.pro.modelInfoCounts}</th>
            </tr></thead>
            <tbody>{respiratoryPerformance.map(row => <tr key={row.H}>
              <th>{row.H} {text.general.months}</th>
              <td>{number(row.AUC)} ({row.AUC_IC95.map(number).join('–')})</td>
              <td>{percent(row.predicho_medio)} / {percent(row.observado_aalen_johansen)}</td>
              <td>{number(row.casos)} / {number(row.controles)}</td>
            </tr>)}</tbody>
          </table>
        </div>
        <p className="muted">{text.pro.modelInfoInterpretation}</p>
      </div>
    </details>
  </>
}

function DataStatus({ s, v }: { s: Session; v: Valid }) {
  const quality = s.quality[s.index]
  return <section className="card professional-status">
    <h2>{text.general.dataStatus}</h2>
    <div className="professional-status-grid">
      <p><strong>{text.general.missing}:</strong> {quality?.ausentes.map(label).join(', ') || text.general.none}</p>
      <p><strong>{text.general.imputed}:</strong> {quality?.imputadas.map(label).join(', ') || text.general.none}</p>
    </div>
    {v.avisos.length ? <Warnings list={v.avisos}/> : <p className="muted">{text.general.noWarnings}</p>}
  </section>
}

function phrase(p: number) {
  const n = frequency(p)
  return n === 0 ? text.family.rare : n === 1 ? text.family.one : i18n.t('family.frequency', { n })
}

function Pictogram({ values }: { values: number[] }) {
  const id = useId()
  const counts = allocate(values)
  const icons = counts.flatMap((count,i) => Array<number>(count).fill(i))
  return <svg viewBox="0 0 200 240" className="pictogram" role="img" aria-label={text.family.chart} aria-describedby={id+'-summary'}>
    <desc id={id+'-summary'}>{text.access.icons} · {counts.map((n,i) => text.family.events[i] + ' ' + n).join('. ')}</desc>
    <defs><g id={id}><circle cx="10" cy="4" r="3.1"/>
      <path d="M7 8h6q4 0 4 4v5h-3v-5h-1v11h-2.6v-6h-.8v6H7V12H6v5H3v-5q0-4 4-4Z"/></g></defs>
    {icons.map((c,i) => <use href={'#' + id} key={i} x={i%10*20} y={Math.floor(i/10)*24} fill={color(c)}/>)}
  </svg>
}

export function Family({ s, v }: { s: Session; v: Valid }) {
  const causes = s.model.categorias.slice(1)
  const nutritionIndex = causes.indexOf('solo_gastrostomia')
  const timeline = months.filter(m => s.model.horizonte.valores_s.includes(m))
  const [horizon, setHorizon] = useState(months[Math.min(1, months.length - 1)] ?? finalMonth)
  const [fullTimelineScale, setFullTimelineScale] = useState(false)
  const values = probabilities(v, horizon)
  const respiration = v.p_respiracion_antes_o_a_la_vez[horizon - 1]
  const nutrition = v.cif[horizon - 1][nutritionIndex]
  const timelinePoints = timeline.map(m => ({
    x: String(m),
    values: [v.p_respiracion_antes_o_a_la_vez[m - 1], v.cif[m - 1][nutritionIndex]],
  }))
  const timelineMax = Math.max(0, ...timelinePoints.flatMap(point => point.values))
  const focusedTimelineMax = Math.min(1, Math.max(0.05, Math.ceil(timelineMax * 20) / 20))
  return <div className="family stack">
    <p>{text.family.intro}</p><p>{text.family.explain}</p>
    <details className="card">
      <summary>{text.family.modelInfoTitle}</summary>
      <div className="stack">
        <p>{text.family.modelInfoWhat}</p>
        <p>{text.family.modelInfoHow}</p>
        <p>{text.family.modelInfoLimits}</p>
      </div>
    </details>
    {familyAction(v.p_respiracion_antes_o_a_la_vez[finalMonth - 1]) && <p className="notice">{text.family.action}</p>}
    {v.avisos.length > 0 && <p>{text.family.caution}</p>}
    <section className="card family-summary">
      <div className="between family-summary-heading">
        <div><p className="eyebrow">{text.family.summaryEyebrow}</p>
          <h2>{text.family.firstEventUntil} {horizon} {text.general.months}</h2></div>
        <div className="horizon-picker" role="group" aria-label={text.family.chooseHorizon}>
          {months.map(m => <button key={m} type="button" aria-pressed={horizon === m}
            onClick={() => setHorizon(m)}>{m} {text.general.months}</button>)}
        </div>
      </div>
      <div className="family-summary-grid">
        <Pictogram values={values}/>
        <div className="family-summary-details">
          <ul className="family-event-list">{values.map((p,i) => <li className="legend" key={i}>
            <span className="swatch" style={{ background: color(i) }}/>
            <span>{text.family.events[i]} · <strong>{phrase(p)}</strong></span>
          </li>)}</ul>
          <div className="family-key-risks">
            <div><span>{text.family.resp}</span><strong>{phrase(respiration)}</strong></div>
            <div><span>{text.family.nutritionFirst}</span><strong>{phrase(nutrition)}</strong></div>
          </div>
        </div>
      </div>
      <p className="muted">{text.family.legend}</p>
    </section>
    <Plot title={text.family.timelineTitle}
      series={[{ name: text.family.timelineResp, color: 2 }, { name: text.family.timelineNutrition, color: 1 }]}
      probability axis={text.general.month}
      probabilityDomain={fullTimelineScale ? [0, 1] : [0, focusedTimelineMax]}
      scaleControls={<div className="chart-scale-control" role="group" aria-label={text.family.scaleLabel}>
        <button type="button" aria-pressed={!fullTimelineScale} onClick={() => setFullTimelineScale(false)}>
          {text.family.scaleFocused.replace('{{max}}', percent(focusedTimelineMax))}
        </button>
        <button type="button" aria-pressed={fullTimelineScale} onClick={() => setFullTimelineScale(true)}>
          {text.family.scaleFull}
        </button>
      </div>}
      scaleNote={fullTimelineScale ? text.family.scaleNoteFull : text.family.scaleNoteFocused
        .replace('{{max}}', percent(focusedTimelineMax))}
      points={timelinePoints}/>
    <p className="muted">{text.family.timelineNote}</p>
    <section className="card family-conversation">
      <h2>{text.family.conversationTitle}</h2>
      <ul>{text.family.conversationQuestions.map(question => <li key={question}>{question}</li>)}</ul>
    </section>
    <p>{text.general.note}</p><p>{limitaciones[0]}</p>
  </div>
}

export function Results({ s, personal }: { s: Session; personal: boolean }) {
  const v = s.current
  return <>
    <VisitPicker s={s}/>
    {!personal && s.research && <CenterComparison s={s}/>}
    {!v.aplica ? <section className="card"><h2>{text.general.notApplicable}</h2>
      {personal ? <p>{avisos.no_aplica}</p> : <Warnings list={v.avisos}/>}</section>
      : personal ? <Family v={v} s={s}/> : <Professional v={v} s={s}/>}
  </>
}

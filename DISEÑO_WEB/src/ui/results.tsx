import { AccessiblePalette, accessibleColors, Marker } from './palette'
import { useContext, useId, useState } from 'react'
import { months, finalMonth } from '@/content/portal'
import { allocate, frequency, percent, probabilities, number, type Valid } from '@/domain/display'
import type { Session } from '@/state/session'
import { Evolution, FigurePanel, cumulative } from './figures'
import { ReportActions } from './informe'
import { color, Plot } from './charts'
import { VisitPicker, Warnings, label } from './common'
import { text, limitaciones } from '@/i18n/localized'
import { Questionnaire } from './questionnaire'
import i18n from '@/i18n'


function Professional({ s, v }: { s: Session; v: Valid }) {
  const [horizon, setHorizon] = useState(6)
  const values = probabilities(v, horizon)
  const metrics = s.model.metricas
  return <div className="stack">
    <ReportActions s={s} horizon={horizon}/>
    <section className="card">
      <div className="between horizon-heading">
        <div><p className="eyebrow">{text.family.summaryEyebrow}</p>
          <h2>{text.family.firstEventUntil} {horizon} {text.general.months}</h2></div>
        <div className="horizon-picker" role="group" aria-label={text.pro.horizon}>
          {months.map(m => <button key={m} type="button" aria-pressed={horizon === m}
            onClick={() => setHorizon(m)}>{m} {text.general.months}</button>)}
        </div>
      </div>
      <p className="muted">{text.pro.horizonNote}</p>
      <div className="family-key-risks risk-strip">
        {values.map((p, index) => <div key={index}><span>{text.family.events[index]}</span><strong>{percent(p)}</strong></div>)}
      </div>
      <p className="muted">{text.general.note}</p>
    </section>
    <DataStatus s={s} v={v}/>
    <section className="card professional-visuals">
      <div className="professional-visual-grid">
        <div className="professional-curve"><FigurePanel f={cumulative(v,horizon)}/></div>
        <div className="professional-horizon-table">
          <h2>{text.pro.horizonTable}</h2>
          <div className="scroll" tabIndex={0} role="region" aria-label={text.access.data}><table>
            <thead><tr><th>{text.pro.cause}</th>{months.map(m => <th key={m} data-selected={m === horizon}>{m} {text.general.months}</th>)}</tr></thead>
            <tbody>{s.model.categorias.map((key,i) => <tr key={key}><th>{i ? text.pro.causes[i-1] : text.events[key]}</th>
              {months.map(m => <td key={m} data-selected={m === horizon}>{percent(probabilities(v, m)[i])}</td>)}</tr>)}
              <tr><th>{text.family.resp}</th>{months.map(m => <td key={m} data-selected={m === horizon}>{percent(v.p_respiracion_antes_o_a_la_vez[m - 1])}</td>)}</tr>
            </tbody>
          </table></div>
          <p className="muted">{text.pro.sumNote}</p>
        </div>
      </div>
    </section>
    <Evolution s={s} horizon={horizon} count={s.index+1}/>
    <details className="card">
      <summary>{text.pro.modelInfoTitle}</summary>
      <div className="stack">
        <p>{text.pro.modelInfoMethod}</p>
        {s.model.center && <p className="notice">{text.training.metrics}</p>}
        <p>{text.pro.modelInfoValidation}</p>
        <div className="scroll" tabIndex={0} role="region" aria-label={text.pro.modelInfoTable}>
          <table>
            <thead><tr>
              <th>{text.pro.modelInfoMetric}</th><th>{text.pro.modelInfoValue}</th>
            </tr></thead>
            <tbody>
              <tr><th>AUC macro (OvR) · 6 {text.general.months}</th><td>{number(metrics.auc_macro_ovr)}</td></tr>
              <tr><th>{text.events.solo_gastrostomia} · AUC</th><td>{number(metrics.auc_gastrostomia_primero)}</td></tr>
              <tr><th>{text.events.solo_vni} · AUC</th><td>{number(metrics.auc_ventilacion_primero)}</td></tr>
              <tr><th>Brier multiclase</th><td>{number(metrics.brier_multiclase)}</td></tr>
              <tr><th>{text.pro.evaluableVisits}</th><td>{number(metrics.visitas_evaluables)} {text.general.visits} / {number(metrics.personas)} {text.general.people}</td></tr>
            </tbody>
          </table>
        </div>
      <p className="muted">{text.pro.modelInfoInterpretation}</p>
      </div>
    </details>
  </div>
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
  const accessible = useContext(AccessiblePalette)
  const id = useId()
  const counts = allocate(values)
  const icons = counts.flatMap((count,i) => Array<number>(count).fill(i))
  return <svg viewBox="0 0 200 240" className="pictogram" role="img" aria-label={text.family.chart} aria-describedby={id+'-summary'}>
    <desc id={id+'-summary'}>{text.access.icons} · {counts.map((n,i) => text.family.events[i] + ' ' + n).join('. ')}</desc>
    <defs><g id={id}><circle cx="10" cy="4" r="3.1"/>
      <path d="M7 8h6q4 0 4 4v5h-3v-5h-1v11h-2.6v-6h-.8v6H7V12H6v5H3v-5q0-4 4-4Z"/></g></defs>
    {icons.map((c,i) => <g key={i} transform={`translate(${i%10*20} ${Math.floor(i/10)*24})`}>
      <use href={'#' + id} fill={accessible ? accessibleColors[c] : color(c)}/>
      {accessible && <Marker index={c} x={10} y={12} scale={0.45} fill="white"/>}
    </g>)}
  </svg>
}

export function Family({ s, v, includeQuestionnaire = false }: { s: Session; v: Valid; includeQuestionnaire?: boolean }) {
  const accessible = useContext(AccessiblePalette)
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
    {includeQuestionnaire && <Questionnaire key={JSON.stringify(s.model.center?.delta)} s={s}/>}
    <p>{text.family.intro}</p><p>{text.family.explain}</p>
    <details className="card">
      <summary>{text.family.modelInfoTitle}</summary>
      <div className="stack">
        <p>{text.family.modelInfoWhat}</p>
        <p>{text.family.modelInfoHow}</p>
        <p>{text.family.modelInfoLimits}</p>
      </div>
    </details>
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
            {accessible ? <svg width="16" height="16" viewBox="-8 -8 16 16" aria-hidden="true" className="shrink-0">
              <Marker index={i}/>
            </svg> : <span className="swatch" style={{ background: color(i) }}/>}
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
  if (!v) return <p className="notice">{text.general.empty}</p>
  return <>
    <VisitPicker s={s}/>
    {!v.aplica ? <section className="card">{!personal && <ReportActions s={s} horizon={6}/>}<h2>{text.general.notApplicable}</h2>
      <Warnings list={v.avisos}/></section>
      : personal ? <Family v={v} s={s} includeQuestionnaire/> : <Professional v={v} s={s}/>}
  </>
}

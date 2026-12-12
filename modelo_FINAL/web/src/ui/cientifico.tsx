import { useState } from 'react'
import { flow, perf, external, ablation, groups, lizio, death, voice, next } from '@/content/science'
import { familyMonths, finalMonth } from '@/content/portal'
import { number, percent } from '@/domain/display'
import { Grid } from './grid'
import { Plot } from './charts'
import { text, limitaciones, exported } from '@/i18n/localized'

const interval = (x: number[] | null) => !x ? '—' :
  x.length === 3 ? number(x[0]) + ' (' + x.slice(1).map(number).join(' – ') + ')' : x.map(number).join(' – ')
const outcome = (key: string) => {
  const clean = key.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'').replaceAll(' ','_')
  return clean.startsWith('respiracion') ? text.events.resp : text.events[clean as keyof typeof text.events] ?? key
}
const month = (h: number) => h + ' ' + text.general.months


function Flow() {
  const f = flow
  const steps = [[text.science.steps,f.pacientes_alsfrs],[text.science.without,f.sin_alsfrs_r],[text.science.with,f.con_alsfrs_r],
    [text.science.single,f.excluidos_una_visita],[text.science.early,f.excluidos_evento_primera_visita],[text.science.sampleSize,f.muestra_principal],[text.science.visits,f.landmarks]]
  return <>
    <ol className="stack">{steps.map(([name,n]) => <li className="between notice" key={name}>
      {name}<strong>{n}</strong></li>)}</ol>
    <Grid headers={[text.science.first,text.science.patients]} rows={Object.entries(f.primer_evento).map(([k,n]) =>
      [k === 'censurado' ? text.science.censored : outcome(k), n])}/>
  </>
}

function Calibration({ rows }: { rows: {predicho: number; observado: number; n?: number}[] }) {
  return <Plot title={text.science.deciles} series={[{ name:text.science.pred,color:2 },{ name:text.science.obs,color:1 }]}
    points={rows.map((r,i) => ({ x: String(i+1), values:[r.predicho,r.observado] }))} probability axis={text.science.decile}/>
}
function Performance() {
  const [all,set] = useState(false)
  const [index,select] = useState(0)
  const rows = all ? perf.todas_las_visitas : perf.primera_visita
  return <>
    <p>{exported(perf.nota)}</p>
    <label className="tick"><input type="checkbox" checked={all} onChange={e => set(e.target.checked)}/>{text.science.all}</label>
    <h3>{all ? text.science.all : text.science.baseline}</h3>
    <Grid headers={[text.general.month,text.pro.cause,'AUC','IC95',text.science.cases,text.science.controls,text.science.pred,text.science.obs,text.science.error]}
      rows={rows.map(r => [r.H,outcome(r.causa),r.AUC,interval(r.AUC_IC95),r.casos,r.controles,
        percent(r.predicho_medio),percent(r.observado_aalen_johansen),percent(r.error_calibracion_deciles)])}/>
    <label className="field">{text.science.deciles}<select value={index} onChange={e => select(+e.target.value)}>
      {rows.map((r,i) => <option key={i} value={i}>{outcome(r.causa)} · {month(r.H)}</option>)}
    </select></label>
    <Calibration rows={rows[index].deciles}/>
    <Grid headers={[text.science.decile,'n',text.science.pred,text.science.obs]} rows={rows[index].deciles.map((r,i) => [i+1,r.n,percent(r.predicho),percent(r.observado)])}/>
  </>
}

function External() {
  const [secondary,set] = useState(false)
  const key = secondary ? 'secundario' : 'principal'
  const data = external[key]
  const [idx,select] = useState(0)
  const keys = Object.keys(data.metaanalisis)
  const selected = keys[idx]
  const rows = data.resultados.filter(r => r.causa + '_' + r.H + 'm' === selected)
  const summary = data.recalibracion_resumen.find(r => r.causa + '_' + r.H + 'm' === selected)!
  const stages = [text.science.before,text.science.sample,text.science.cv]
  const meta = Object.entries(data.metaanalisis)
  return <>
    <p className="notice">{text.science.recal}</p><p>{text.science.scope}</p>
    <h3>{text.center.impact} · {month(finalMonth)}</h3>
    <p>{text.center.scope}</p>
    <Grid headers={[text.pro.cause,...[text.science.avg,text.science.meanGroup].flatMap(k =>
      [k + ' · ' + text.science.before,k + ' · ' + text.center.after])]}
      rows={data.recalibracion_resumen.filter(x => x.H === finalMonth).map(x => [outcome(x.causa),
        x.media_abs_pred_menos_obs_pp_antes,x.media_abs_pred_menos_obs_pp_validacion_cruzada,
        x.media_error_grupos_pp_antes,x.media_error_grupos_pp_validacion_cruzada])}/>
    <label className="field">{text.science.analysis}<select value={key} onChange={e => set(e.target.value === 'secundario')}>
      <option value="principal">{text.science.principal}</option><option value="secundario">{text.science.secondary}</option>
    </select></label>
    <p className="muted">{exported(external.regla[key])}</p>
    {!secondary && <details><summary>{text.science.group} · {text.science.before}</summary>
      <Grid headers={[text.science.group,'n']} rows={Object.entries(external.grupos_crudos)}/></details>}
    <h3>{text.science.meta}</h3>
    <Grid headers={[text.pro.cause,text.science.range,text.science.pool,'IC95','I²',text.science.pi,'k','τ² (logit)','Q']}
      rows={meta.map(([k,r]) => [outcome(k.slice(0,k.lastIndexOf('_'))) + ' · ' + k.split('_').at(-1),
        interval(r.rango_AUC),r.AUC_combinado,interval(r.IC95),percent(r.I2),interval(r.intervalo_prediccion_95),r.k,r.tau2_logit,r.Q])}/>
    <label className="field">{text.science.centers}<select value={idx} onChange={e => select(+e.target.value)}>
      {keys.map((k,i) => <option key={k} value={i}>{outcome(k.slice(0,k.lastIndexOf('_')))} · {k.split('_').at(-1)}</option>)}
    </select></label>
    <Grid headers={[text.science.group,'n',text.science.cases,text.science.controls,'AUC','IC95',text.science.pred,text.science.obs,text.science.gap,text.science.error,'logit AUC','EE',text.science.method]}
      rows={rows.map(r => [r.grupo,r.n,r.casos,r.controles,r.AUC,interval(r.AUC_IC95),percent(r.predicho),percent(r.observado),r.pred_menos_obs_pp,percent(r.error_calibracion_deciles),r.logit_AUC,r.ee_logit_AUC,r.metodo_ajuste])}/>
    <h3>{text.science.recalibration}</h3>
    <Grid headers={[text.science.stage,text.science.avg,text.science.max,text.science.meanGroup]} rows={(['antes','en_muestra','validacion_cruzada'] as const).map((suffix,i) =>
      [stages[i],summary[`media_abs_pred_menos_obs_pp_${suffix}`],summary[`max_abs_pred_menos_obs_pp_${suffix}`],summary[`media_error_grupos_pp_${suffix}`]])}/>
    {Object.entries(data.recalibracion).map(([group,detail]) => <details key={group}><summary>{exported(group)}</summary>
      <p>{text.science.adjustment} · {Object.entries(detail.delta_intercepto).map(([c,x]) => outcome(c) + ' ' + number(x)).join(' · ')}</p>
      <Grid headers={[text.science.stage,text.science.pred,text.science.obs,text.science.gap,text.science.error + ' (pp)','AUC']}
        rows={[detail.antes,detail.despues_en_muestra,detail.despues_validacion_cruzada_2_mitades].flatMap((series,i) =>
          series.filter(r => r.causa + '_' + r.H + 'm' === selected).map(r =>
            [stages[i],percent(r.predicho),percent(r.observado),r.predicho_menos_observado_pp,r.error_calibracion_grupos_pp,r.AUC]))}/>
    </details>)}
  </>
}

function Lizio() {
  const [index,set] = useState(0)
  const deciles = Object.entries(lizio.deciles)
  return <>
    <p>{lizio.referencia} · {month(lizio.H)}</p><p>{exported(lizio.formula)}</p>
    <Grid headers={[text.science.group,text.general.model,'n',text.science.cases,text.science.controls,'AUC','IC95','Brier',text.science.pred,text.science.obs,text.science.error,'Δ AUC (IC)']}
      rows={lizio.filas.map(r => [r.grupo,r.modelo,r.n,r.casos,r.controles,r.AUC,interval(r.AUC_IC95),r.brier,
        percent(r.predicho),percent(r.observado),percent(r.error_calibracion_deciles),interval(r.diferencia_auc_nuestro_menos_lizio)])}/>
    <label className="field">{text.science.deciles}<select value={index} onChange={e => set(+e.target.value)}>
      {deciles.map(([k],i) => <option key={k} value={i}>{exported(k.replace('|',' · '))}</option>)}
    </select></label>
    <Calibration rows={deciles[index][1]}/>
    <Grid headers={[text.science.excluded,'n']} rows={Object.entries(lizio.excluidos)}/>
  </>
}

function OtherResults({ section }: { section: string }) {
  if (section === 'groups') return <>
    <p>{text.science.baseline} · {month(groups.H)} · n ≥ {groups.n_minimo}</p>
    <Grid filter headers={[text.pro.variable,text.science.subgroup,text.pro.cause,'n',text.science.cases,'AUC','IC95',text.science.pred,text.science.obs,text.science.gap]}
      rows={groups.filas.map(r => [r.variable,r.subgrupo,outcome(r.causa),r.n,r.casos,r.AUC,interval(r.AUC_IC95),percent(r.predicho),percent(r.observado),r.diferencia_pp])}/>
  </>
  if (section === 'ablation') return <>
    <p>{text.science.accepted} · {ablation.bloques_aceptados.join(', ') || text.general.none}</p><p>{text.science.cautionAblation}</p>
    <Grid filter headers={[text.science.config,text.science.set,text.general.month,text.pro.cause,'AUC','Δ AUC','IC',text.science.pred,text.science.obs,'ICI',text.science.maxsub,text.science.criteria]}
      rows={ablation.filas.map(r => [r.config,r.conjunto === 'primera' ? text.science.baseline : text.science.all,r.H,outcome(r.causa),r.AUC,r.dif_AUC,interval([r.dif_lo,r.dif_hi]),percent(r.pred),percent(r.obs),r.ici,r.max_subgrupo_pp,r.criterios])}/>
  </>
  if (section === 'death') return <>
    <p>{text.science.window} · {text.science.principal} {death.principal_dias}</p>
    <Grid filter headers={[text.science.window,text.general.month,text.pro.cause,'AUC',text.science.pred + ' (%)',text.science.obs + ' (%)']}
      rows={death.filas.map(r => [r.ventana_dias,r.H,outcome(r.causa),r.AUC,r.predicho_pct,r.observado_pct])}/>
  </>
  if (section === 'voice') return <>
    <p className="notice">{text.science.noVoice}</p><p>{voice.cita} · n = {voice.n_pacientes}</p>
    <p>{text.science.set} · {voice.mejor_conjunto} · PRO-ACT · {voice.degradacion.pacientes_proact} {text.science.patients.toLowerCase()}</p>
    <Grid headers={[text.science.method,'MAE','IC','Spearman','IC',text.science.sensitivity,text.science.specificity,'n (' + text.science.obs + ')','n (' + text.science.pred + ')']} rows={Object.entries(voice.metricas).map(([k,r]) =>
      [k,r.MAE,interval(r.MAE_IC),r.spearman,interval(r.spearman_IC),interval(r.bulbar_le6.sensibilidad),interval(r.bulbar_le6.especificidad),r.bulbar_le6.n_reales,r.bulbar_le6.n_predichos])}/>
    <Grid headers={[text.general.month,text.pro.cause,text.science.real + ' · AUC',text.science.proxy + ' · AUC',text.science.interval]}
      rows={voice.degradacion.resumen_auc.map(r => [r.H,outcome(r.causa),r.bulbar_real,r.voz_mejor_conjunto,interval(r.voz_intervalo)])}/>
    <Grid filter headers={[text.science.scenario,text.general.month,text.pro.cause,'AUC',text.science.interval,text.science.pred,text.science.obs,text.science.error]}
      rows={voice.degradacion.filas.map(r => [r.escenario,r.H,outcome(r.causa),r.AUC,interval(r.AUC_intervalo),percent(r.predicho),percent(r.observado),percent(r.error_calibracion)])}/>
  </>
  if (section === 'next') return <>
    <p className="notice">{text.science.caution}</p><p>{exported(next.nota)}</p>
    {[next.desde_gastrostomia,next.desde_vni].map((set,i) => <section key={i}><h3>{i ? text.science.afterV : text.science.afterG}</h3>
      <Grid headers={[text.science.group,'n',text.science.other,text.events.muerte,...familyMonths.flatMap(m => [text.science.other + ' · ' + month(m),text.events.muerte + ' · ' + month(m)])]}
        rows={Object.entries(set).map(([key,r]) => [key === 'todos' ? text.science.total : key === 'inicio_bulbar' ? text.form.bulbar : text.form.no_bulbar,r.n,r.eventos_otro,r.muertes,
          ...familyMonths.flatMap(m => [percent(Reflect.get(r,'otro_tratamiento_' + m + 'm')),percent(Reflect.get(r,'muerte_' + m + 'm'))])])}/>
    </section>)}
  </>
  return <><p className="notice">{text.science.recal}</p>{limitaciones.map(x => <p key={x}>{x}</p>)}<p>{lizio.referencia}</p><p>{voice.cita}</p></>
}

const sections = ['flow','performance','external','groups','lizio','ablation','death','voice','next','refs'] as const
export function Science() {
  const [section,set] = useState<typeof sections[number]>('flow')
  return <>
    <div className="row">{sections.map(k => <button key={k} className="section-tab" aria-pressed={section === k}
      onClick={() => set(k)}>{text.science[k]}</button>)}</div>
    <section className="card" key={section}><h2>{text.science[section]}</h2>
      {section === 'flow' ? <Flow/> : section === 'performance' ? <Performance/> :
        section === 'external' ? <External/> : section === 'lizio' ? <Lizio/> : <OtherResults section={section}/>}
    </section>
  </>
}

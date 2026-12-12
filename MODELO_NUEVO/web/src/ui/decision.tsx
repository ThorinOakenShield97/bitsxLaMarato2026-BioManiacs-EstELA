import { useState } from 'react'
import { decisiones } from '../../model/resultados/utilidad.json'
import { percent } from '@/domain/display'
import { Plot } from './charts'
import { Grid } from './grid'
import { text, exported } from '@/i18n/localized'

export function Decision() {
  const t = text.decision
  const [index, set] = useState(0)
  const [position, select] = useState(0)
  const d = decisiones[index]
  const row = d.curva[position]
  const strategies = [text.general.model,text.science.total,t.none,t.rule]
  const breakdown = d.por_cada_100.filter(r => r.estrategia.startsWith('Regla') ||
    Number(r.estrategia.match(/([\d.,]+)\s*%/)?.[1].replace(',','.')) / 100 === row.pt)
  return <>
    <p className="notice">{t.research} · {t.warning}</p>
    <section className="card">
      <label className="field">{t.select}<select value={index} onChange={e => { set(+e.target.value); select(0) }}>
        {decisiones.map((option,i) => <option key={option.id} value={i}>{exported(option.titulo)}</option>)}
      </select></label>
      <p>{t.rule} · {exported(d.regla)}</p><p>{t.incidence} · {percent(d.incidencia_total)}</p>
    </section>
    <Plot title={t.benefit} axis={t.pt} series={strategies.map((name,i) => ({ name, color:i+1 }))}
      points={d.curva.map(r => ({ x:percent(r.pt),values:[r.modelo,r.todos,0,r.regla] }))}/>
    <section className="card">
      <label className="field">{t.pt} · {percent(row.pt)}
        <input type="range" min={0} max={d.curva.length - 1} value={position}
          aria-valuetext={percent(row.pt)} onChange={e => select(+e.target.value)}/>
      </label>
      <div className="row">{d.por_cada_100.map(r => {
        const match = r.estrategia.match(/([\d.,]+)\s*%/)
        if (!match || r.estrategia.startsWith('Regla')) return null
        const i = d.curva.findIndex(x => x.pt === Number(match[1].replace(',','.')) / 100)
        return i < 0 ? null : <button className="section-tab" key={i} aria-pressed={i === position}
          onClick={() => select(i)}>{percent(d.curva[i].pt)}</button>
      })}</div>
      <Grid headers={[t.pt,...strategies,t.observed,t.share]}
        rows={[[percent(row.pt),row.modelo,row.todos,0,row.regla,row.eventos_grupo,percent(row.prop_grupo)]]}/>
      <h2>{t.per}</h2>
      {!breakdown.some(r => !r.estrategia.startsWith('Regla')) && <p className="muted">{t.available}</p>}
      <Grid headers={[t.strategy,t.consider,t.with,t.without,t.miss,t.total,text.science.sensitivity,t.observed]}
        rows={breakdown.map(r => [r.estrategia,r.planteados,r.con_evento,r.sin_evento,r.escapan,r.total_eventos,r.sensibilidad == null ? null : percent(r.sensibilidad),r.eventos_obs_grupo])}/>
    </section>
  </>
}

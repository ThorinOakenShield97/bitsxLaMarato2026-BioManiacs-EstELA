import type { Session } from '@/state/session'
import { text, limitaciones } from '@/i18n/localized'
import { number } from '@/domain/display'
import { Grid } from './grid'

export function Science({ s }: { s: Session }) {
  const m = s.model.metricas
  const rows = [
    [text.pro.aucMacro, number(m.auc_macro_ovr)],
    [text.pro.aucGastro, number(m.auc_gastrostomia_primero)],
    [text.pro.aucResp, number(m.auc_ventilacion_primero)],
    [text.pro.brier, number(m.brier_multiclase)],
    [text.pro.evaluableVisits, number(m.visitas_evaluables)],
    [text.pro.people, number(m.personas)],
  ]
  return <div className="stack">
    <section className="card"><h2>{text.pro.modelInfoTitle}</h2>
      {s.model.center && <p className="notice">{text.training.metrics}</p>}
      <p>{text.pro.modelInfoMethod}</p><p>{text.pro.modelInfoValidation}</p>
      <Grid headers={[text.pro.modelInfoMetric, text.pro.modelInfoValue]} rows={rows}/>
      <p className="muted">{text.pro.modelInfoInterpretation}</p>
    </section>
    <section className="card"><h2>{text.general.limits}</h2>
      {limitaciones.map(item => <p key={item}>{item}</p>)}
      <p>{text.pro.validationPartition}</p>
      <p>{text.pro.validationHoldout}</p>
    </section>
  </div>
}

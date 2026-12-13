import { FEATURE_NAMES, type Continuous, type Model } from './model'
import type { DerivedFeatures, Patient, Prediction, QualityReport, Visit, Warning } from './types'
import { calculateCurves } from './calculation'

type ApplicabilityDetail = 'gastrostomia' | 'ventilacion' | 'evento_en_visita_anterior'
type Applicability = { aplica: true } | { aplica: false; detalle: ApplicabilityDetail }

function kg(visit: Visit) {
  if (visit.peso == null) return null
  return visit.peso_unidad === 'lb' ? visit.peso * 0.45359237 : visit.peso
}

function eventDetail(model: Model, visit: Visit): ApplicabilityDetail | null {
  const rule = model.metadata.reglas.elegibilidad
  if (rule.gastrostomia_registrada && visit.gastrostomia) return 'gastrostomia'
  if (visit.q3 != null && visit.q3 <= rule.q3_gastrostomia_menor_igual) return 'gastrostomia'
  if (rule.q5b_positivo && visit.q5b === true) return 'gastrostomia'
  if (rule.ventilacion_registrada && visit.vni) return 'ventilacion'
  if (visit.q12 != null && visit.q12 <= rule.q12_ventilacion_menor_igual) return 'ventilacion'
  return null
}

export function checkApplicability(model: Model, visit: Visit, history: readonly Visit[] = []): Applicability {
  const prior = history.filter(row => row.dia < visit.dia).sort((a, b) => a.dia - b.dia)
  const earlierEvent = prior.some(row => eventDetail(model, row) != null)
  const currentEvent = eventDetail(model, visit)
  if (currentEvent) return { aplica: false, detalle: currentEvent }
  return earlierEvent ? { aplica: false, detalle: 'evento_en_visita_anterior' } : { aplica: true }
}

function withinMeasurementWindow(
  records: readonly Visit[], index: number, kind: 'FVC' | 'SVC', model: Model,
) {
  const current = records[index]
  const rules = model.metadata.reglas
  for (let i = index; i >= 0; i--) {
    const visit = records[i]
    const value = visit.vc_tipo === kind ? visit.vc : null
    if (value == null || value < rules.vc_min || value > rules.vc_max) continue
    if (current.dia - visit.dia <= rules.ventana_vc_dias) return { value, type: kind }
    return null
  }
  return null
}

function featuresAt(model: Model, patient: Patient, records: readonly Visit[], index: number): DerivedFeatures {
  const visit = records[index]
  const rules = model.metadata.reglas
  const monthAtVisit = patient.meses_inicio_primera == null ? null :
    Math.round((patient.meses_inicio_primera + visit.dia / rules.dias_por_mes) * 100) / 100
  const capacity = rules.preferencia_vc.map(type => withinMeasurementWindow(records, index, type, model))
    .find(value => value != null)
  const currentKg = records.slice(0, index + 1).map(kg)
  const baseWeight = currentKg.find(value => value != null && value >= rules.peso_min_kg && value <= rules.peso_max_kg)
  let latestWeight: number | null = null
  for (let i = index; i >= 0; i--) {
    const value = currentKg[i]
    if (value == null || value < rules.peso_min_kg || value > rules.peso_max_kg) continue
    if (visit.dia - records[i].dia <= rules.ventana_peso_dias) latestWeight = value
    break
  }
  const weightChange = baseWeight == null || latestWeight == null ? null : (latestWeight / baseWeight - 1) * 100
  return {
    edad: patient.edad,
    meses_inicio: monthAtVisit,
    bulbar: visit.bulbar,
    respiratoria: visit.respiratoria,
    motora: visit.motora,
    vc: capacity?.value ?? null,
    cambio_peso: weightChange != null && Math.abs(weightChange) <= rules.cambio_peso_max_pct
      ? Math.round(weightChange * 1000) / 1000 : null,
    vc_tipo: capacity?.type ?? null,
  }
}

function assess(model: Model, patient: Patient, records: readonly Visit[]): Prediction[] {
  const visits = [...records].sort((a, b) => a.dia - b.dia)
  let previousEvent = false
  return visits.map((visit, index) => {
    const reason = eventDetail(model, visit)
    const applies = reason == null && !previousEvent
    const d = featuresAt(model, patient, visits, index)
    const avisos: Warning[] = []
    if (reason) avisos.push({ codigo: 'no_aplica', detalle: reason })
    else if (previousEvent) avisos.push({ codigo: 'no_aplica', detalle: 'evento_en_visita_anterior' })
    if (visit.autoinforme) avisos.push({ codigo: 'autoinforme' })

    const ausentes: Continuous[] = FEATURE_NAMES.filter(key => d[key] == null)
    ausentes.forEach(variable => avisos.push({ codigo: 'sin_dato', variable }))

    const rules = model.metadata.reglas
    const hasCapacityPreviously = visits.slice(0, index + 1).some(row => row.vc != null)
    const hasRecentCapacity = withinMeasurementWindow(visits, index, 'FVC', model) ??
      withinMeasurementWindow(visits, index, 'SVC', model)
    if (!hasRecentCapacity && hasCapacityPreviously) avisos.push({ codigo: 'dato_antiguo', variable: 'vc' })
    const hasValidWeight = visits.slice(0, index + 1).some(row => {
      const value = kg(row)
      return value != null && value >= rules.peso_min_kg && value <= rules.peso_max_kg
    })
    if (d.cambio_peso == null && hasValidWeight) {
      const reference = visits.slice(0, index + 1).map(kg).find(value => value != null && value >= rules.peso_min_kg && value <= rules.peso_max_kg)
      const recent = visits.slice(0, index + 1).map((row, i) => ({ row, i })).reverse().find(({ row, i }) => {
        const value = kg(row)
        return value != null && value >= rules.peso_min_kg && value <= rules.peso_max_kg &&
          visit.dia - visits[i].dia <= rules.ventana_peso_dias
      })
      if (reference != null && recent) {
        const recentWeight = kg(recent.row)!
        if (Math.abs((recentWeight / reference - 1) * 100) > rules.cambio_peso_max_pct)
          avisos.push({ codigo: 'cambio_peso_descartado' })
      } else avisos.push({ codigo: 'dato_antiguo', variable: 'peso' })
    }

    const outOfRange: Continuous[] = []
    model.metadata.variables.forEach(meta => {
      const value = d[meta.id]
      if (value != null && (value < meta.min || value > meta.max)) {
        outOfRange.push(meta.id)
        avisos.push({ codigo: 'fuera_rango', variable: meta.id, valor: value, minimo: meta.min, maximo: meta.max })
      }
    })
    previousEvent ||= reason != null

    const base: Omit<Extract<Prediction, { aplica: true }>, keyof ReturnType<typeof calculateCurves>> = {
      indice_visita: index, dia: visit.dia, visita_agregada: visit,
      variables_derivadas: d, aplica: true, avisos,
    }
    if (!applies || outOfRange.length) return { ...base, aplica: false } as Prediction
    return { ...base, aplica: true, ...calculateCurves(model, d) }
  })
}

export function deriveFeatures(model: Model, patient: Patient, records: readonly Visit[], index: number) {
  const visits = [...records].sort((a, b) => a.dia - b.dia)
  const result = visits[index]
  if (!result) throw new RangeError('Índice de visita inválido')
  return featuresAt(model, patient, visits, index)
}

export function predict(model: Model, patient: Patient, records: readonly Visit[], index: number): Prediction {
  const result = assess(model, patient, records)[index]
  if (!result) throw new RangeError('Índice de visita inválido')
  return result
}

export function predictAllVisits(model: Model, patient: Patient, records: readonly Visit[] = patient.registros) {
  return assess(model, patient, records)
}

export function dataQuality(model: Model, patient: Patient, records: readonly Visit[] = patient.registros): QualityReport {
  return assess(model, patient, records).map(result => {
    const ausentes = FEATURE_NAMES.filter(key => result.variables_derivadas[key] == null)
    return { ...result, ausentes, imputadas: result.aplica ? ausentes : [] }
  })
}

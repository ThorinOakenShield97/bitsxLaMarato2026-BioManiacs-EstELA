import type { Model, Continuous } from './model'
import type { Curves, Offsets, DerivedFeatures, Patient, Visit } from './types'
import { aggregate, capacitySeries, latest, slope, weightSeries, type Aggregate } from './series'
import { calculateCurves } from './calculation'

type Detail = 'gastrostomia' | 'vni' | 'evento_en_visita_anterior'
export type Applicability = { aplica: true } | { aplica: false; detalle: Detail }
export type Warning =
  | { codigo: 'no_aplica'; detalle: Detail }
  | { codigo: 'sin_dfs' | 'autoinforme' | 'inicio_no_plausible' | 'peso_salto_descartado' }
  | { codigo: 'dato_antiguo'; variable: 'vc' | 'peso' }
  | { codigo: 'pendiente_no_calculable'; variable: 'pend_bulbar' | 'pend_vc' }
  | { codigo: 'fuera_rango'; variable: Continuous; valor: number; p1: number; p99: number }

interface Assessment {
  indice_visita: number
  dia: number
  visita_agregada: Omit<Aggregate, 'dia'>
  variables_derivadas: DerivedFeatures
  aplica: boolean
  avisos: Warning[]
}

export type Prediction = Assessment & (({ aplica: true } & Curves) | { aplica: false })
export type QualityReport = Array<Assessment & { ausentes: Continuous[]; imputadas: Continuous[] }>

function applicability(current: Aggregate, previousEvent: boolean): Applicability {
  if (current.evt_gastro) return { aplica: false, detalle: 'gastrostomia' }
  if (current.evt_vni) return { aplica: false, detalle: 'vni' }
  return previousEvent ? { aplica: false, detalle: 'evento_en_visita_anterior' } : { aplica: true }
}

/** Incluir el resto de registros en history para detectar eventos anteriores y duplicados. */
export function checkApplicability(model: Model, visit: Visit, history: readonly Visit[] = []): Applicability {
  const days = aggregate(model.parametros, [...history.filter(r => r.dia <= visit.dia), visit])
  const current = days.pop()
  if (!current || current.dia !== visit.dia) throw new RangeError('Sin visita ALSFRS-R en este día')
  return applicability(current, days.some(v => v.evt_gastro || v.evt_vni))
}

function assess(model: Model, patient: Patient, records: readonly Visit[]): Assessment[] {
  const p = model.parametros
  const days = aggregate(p, records)
  const capacities = capacitySeries(p.capacidad_vital, records)
  const weights = weightSeries(p.peso, records)
  const bulbarPoints = days.flatMap(v => v.bulbar == null ? [] : [{ dia: v.dia, value: v.bulbar }])
  const onset = patient.meses_inicio_primera == null ? null :
    -patient.meses_inicio_primera * p.tiempo.dias_por_mes
  const plausible = onset != null && onset >= p.inicio_sintomas.dia_inicio_min &&
    onset <= p.inicio_sintomas.dia_inicio_max
  let previousEvent = false
  return days.map((day, indice_visita) => {
    const { dia, ...visita_agregada } = day
    const status = applicability(day, previousEvent)
    previousEvent = !status.aplica
    const months = plausible ? (dia - onset) / p.tiempo.dias_por_mes : null
    const weight = latest(weights.accepted, dia, p.peso.ventana_dias)
    const capacity = p.capacidad_vital.preferencia_tipo.map(type => ({
      type, value: latest(capacities.byType[type], dia, p.capacidad_vital.ventana_dias),
    })).find(c => c.value != null)

    const d: DerivedFeatures = {
      bulbar: day.bulbar, respiratoria: day.respiratoria,
      vc: capacity?.value ?? null, vc_tipo: capacity?.type ?? null,
      peso_pct_cambio: weight == null ? null : (weight / weights.accepted[0].value - 1) * p.peso.factor_porcentaje,
      dfs: months != null && months > p.dfs.meses_min_exclusivo && day.total != null
        ? (p.dfs.puntuacion_max - day.total) / months : null,
      pend_bulbar: slope(p, bulbarPoints, dia), pend_vc: slope(p, capacities.daily, dia),
      edad: patient.edad ?? null, meses_desde_inicio: months,
      sexo_mujer: patient.sexo == null ? null : Number(patient.sexo === 'mujer'),
      inicio_bulbar: patient.inicio === 'limb and bulbar' ? 'bulbar' : patient.inicio ?? 'desconocido',
    }

    const avisos: Warning[] = []
    if (!status.aplica) avisos.push({ codigo: 'no_aplica', detalle: status.detalle })
    if (day.autoinforme) avisos.push({ codigo: 'autoinforme' })
    if (onset != null && !plausible) avisos.push({ codigo: 'inicio_no_plausible' })
    if (d.dfs == null) avisos.push({ codigo: 'sin_dfs' })
    if (!capacity && capacities.daily.some(x => x.dia <= dia)) avisos.push({ codigo: 'dato_antiguo', variable: 'vc' })
    if (weight == null && weights.accepted.some(x => x.dia <= dia)) avisos.push({ codigo: 'dato_antiguo', variable: 'peso' })
    if (weights.rejected.some(x => x <= dia)) avisos.push({ codigo: 'peso_salto_descartado' })
    for (const variable of ['pend_bulbar', 'pend_vc'] as const) {
      if (d[variable] == null) avisos.push({ codigo: 'pendiente_no_calculable', variable })
    }
    if (status.aplica) {
      for (const v of model.variables) {
        if (v.tipo !== 'continua') continue
        const valor = d[v.nombre]
        if (valor != null && (valor < v.p1 || valor > v.p99)) {
          avisos.push({ codigo: 'fuera_rango', variable: v.nombre, valor, p1: v.p1, p99: v.p99 })
        }
      }
    }
    return { indice_visita, dia, visita_agregada, variables_derivadas: d, aplica: status.aplica, avisos }
  })
}

function atVisit(model: Model, patient: Patient, records: readonly Visit[], index: number) {
  const visit = assess(model, patient, records)[index]
  if (!visit) throw new RangeError('Índice de visita ALSFRS-R inválido')
  return visit
}

/** El índice es cronológico, desde cero, tras agrupar días y excluir mediciones aisladas. */
export function deriveFeatures(model: Model, patient: Patient, records: readonly Visit[], index: number) {
  return atVisit(model, patient, records, index).variables_derivadas
}

function score(model: Model, visit: Assessment, offsets?: Offsets): Prediction {
  if (!visit.aplica) return { ...visit, aplica: false }
  return { ...visit, aplica: true, ...calculateCurves(model, visit.variables_derivadas, offsets) }
}

/** Una visita no aplicable conserva sus avisos y carece de campos predictivos. */
export function predict(model: Model, patient: Patient, records: readonly Visit[], index: number, offsets?: Offsets): Prediction {
  return score(model, atVisit(model, patient, records, index), offsets)
}

/** Todas las visitas en orden cronológico, incluidas las no aplicables. */
export function predictAllVisits(model: Model, patient: Patient, records: readonly Visit[] = patient.registros, offsets?: Offsets) {
  return assess(model, patient, records).map(v => score(model, v, offsets))
}

/** Calidad de las entradas antes de calcular probabilidades. */
export function dataQuality(model: Model, patient: Patient, records: readonly Visit[] = patient.registros): QualityReport {
  return assess(model, patient, records).map(v => {
    const ausentes = model.variables.flatMap(x =>
      x.tipo === 'continua' && v.variables_derivadas[x.nombre] == null ? [x.nombre] : [])
    return { ...v, ausentes, imputadas: v.aplica ? ausentes : [] }
  })
}

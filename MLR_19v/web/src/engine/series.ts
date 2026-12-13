import type { Parameters, Item } from './parameters'
import type { Visit } from './types'

type Reading = number | null | undefined
type Point = { dia: number; value: number }

function mean(values: Reading[]) {
  const valid = values.filter(x => x != null)
  return valid.length ? valid.reduce((a, b) => a + b, 0) / valid.length : null
}

function completeSum(values: Reading[]) {
  return values.some(x => x == null) ? null : values.reduce<number>((sum, x) => sum + (x ?? 0), 0)
}

function byDay<T extends { dia: number }>(records: readonly T[]) {
  const days = new Map<number, T[]>()
  for (const record of records) {
    const group = days.get(record.dia) ?? []
    group.push(record)
    days.set(record.dia, group)
  }
  return [...days].sort(([a], [b]) => a - b)
}

/** Las mediciones aisladas no originan visitas ALSFRS-R. */
export function aggregate(p: Parameters, records: readonly Visit[]) {
  const { alsfrs: scale, aplicabilidad: rules } = p
  const clinical = records.filter(r => scale.items.some(k => r.items?.[k] != null) ||
    r.bulbar != null || r.respiratoria != null || r.total != null)

  return byDay(clinical).map(([dia, group]) => {
    const evt_gastro = group.some(r =>
      (r.items?.q3 != null && r.items.q3 <= rules.gastrostomia_q3_max) ||
      (rules.gastrostomia_si_q5b_informado && r.items?.q5b != null) ||
      (rules.gastrostomia_si_casilla && r.gastrostomia))
    const evt_vni = group.some(r =>
      (r.items?.q12 != null && r.items.q12 <= rules.vni_r3_max) ||
      (rules.vni_si_casilla && r.vni))
    const items = Object.fromEntries(scale.items.map(k =>
      [k, mean(group.map(r => r.items?.[k]))])) as Record<Item, number | null>
    const q5 = scale.q5_orden.map(k => items[k]).find(x => x != null)
    const given = mean(group.map(r => r.total))
    const score = given ?? completeSum(scale.items_total.map(k => k === 'q5' ? q5 : items[k]))
    const total = score != null && score >= scale.total_min && score <= scale.total_max ? score : null
    const bulbar = completeSum(scale.items_bulbar.map(k => items[k])) ?? mean(group.map(r => r.bulbar))
    const respiratoria = completeSum(scale.items_respiratoria.map(k => items[k])) ??
      mean(group.map(r => r.respiratoria))
    return {
      dia, n_registros: group.length, evt_gastro, evt_vni, items, bulbar, respiratoria, total,
      total_calculado: given === null && score != null,
      autoinforme: group.some(r => r.autoinforme),
    }
  })
}

export type Aggregate = ReturnType<typeof aggregate>[number]

export function capacitySeries(p: Parameters['capacidad_vital'], records: readonly Visit[]) {
  const byType: Record<'FVC' | 'SVC', Point[]> = { FVC: [], SVC: [] }
  const daily: Point[] = []
  for (const [dia, group] of byDay(records)) {
    let preferred: Point | undefined
    for (const type of p.preferencia_tipo) {
      const values = group.filter(r => r.vc_tipo === type).flatMap(r => r.vc_intentos ?? [r.vc])
        .filter((x): x is number => x != null && x >= p.intento_min_pct && x <= p.intento_max_pct)
      if (!values.length) continue
      const point = { dia, value: Math.max(...values) }
      byType[type].push(point)
      preferred ??= point
    }
    if (preferred) daily.push(preferred)
  }
  return { byType, daily }
}

export function weightSeries(p: Parameters['peso'], records: readonly Visit[]) {
  const weights = records.flatMap(r => {
    if (r.peso == null || r.peso <= p.minimo_exclusivo) return []
    const key = r.peso_unidad?.trim().toLowerCase() ?? ''
    const unit = Object.hasOwn(p.unidades, key) ? p.unidades[key] : undefined
    return [{ dia: r.dia, weight: r.peso, unit }]
  })
  // La moda de unidades se determina con toda la historia, como en motor_web.py.
  const counts = { kg: 0, lb: 0 }
  for (const w of weights) if (w.unit) counts[w.unit]++
  const fallback = counts.kg === counts.lb
    ? (counts.kg ? p.desempate_unidad : p.unidad_si_ninguna)
    : (counts.kg > counts.lb ? 'kg' : 'lb')
  const accepted: Point[] = []
  const rejected: number[] = []
  for (const [dia, group] of byDay(weights)) {
    const value = group.reduce((sum, w) => sum + w.weight * p.factor_a_kg[w.unit ?? fallback], 0) / group.length
    const previous = accepted.at(-1)
    if (previous && Math.abs(value / previous.value - 1) > p.salto_max_relativo) rejected.push(dia)
    else accepted.push({ dia, value })
  }
  return { accepted, rejected }
}

export function latest(series: Point[], day: number, window: number) {
  for (let i = series.length - 1; i >= 0; i--) {
    const point = series[i]
    if (point.dia <= day) return day - point.dia <= window ? point.value : null
  }
  return null
}

export function slope(p: Parameters, series: Point[], day: number) {
  const rules = p.pendientes
  const points = series.filter(x => x.dia >= day - rules.ventana_dias && x.dia <= day)
  if (points.length < rules.minimo_medidas ||
      points[points.length - 1].dia - points[0].dia < rules.minimo_dias_entre_extremos) return null
  const xs = points.map(x => x.dia / p.tiempo.dias_por_mes)
  const ys = points.map(x => x.value)
  const mx = mean(xs)!
  const my = mean(ys)!
  let numerator = 0
  let denominator = 0
  xs.forEach((x, i) => {
    numerator += (x - mx) * (ys[i] - my)
    denominator += (x - mx) ** 2
  })
  return numerator / denominator
}

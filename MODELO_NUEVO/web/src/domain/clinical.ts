import { z } from 'zod'
import type { Model, Patient, Visit } from '@/engine'
import { text } from '@/i18n/localized'

const fields = z.object({
  date: z.string(), age: z.string(), sex: z.string(), onset: z.string(), months_start: z.string(),
  bulbar: z.string(), respiratoria: z.string(), total: z.string(),
  vc: z.string(), type: z.string(), weight: z.string(), unit: z.string(),
  q3: z.string(), q5b: z.enum(['si', 'no', 'no_consta']), r3: z.string(),
  vni: z.boolean(), autoinforme: z.boolean(),
})
export type FormData = z.infer<typeof fields>
export type History = { id: string; entries: FormData[] }

export const empty: FormData = {
  date: '', age: '', sex: '', onset: 'desconocido', months_start: '',
  bulbar: '', respiratoria: '', total: '', vc: '', type: 'FVC', weight: '', unit: 'kg',
  q3: 'no_consta', q5b: 'no_consta', r3: 'no_consta', vni: false, autoinforme: false,
}

export function validation(model: Model, rows: FormData[], index: number) {
  const { alsfrs: a, capacidad_vital: vc, peso } = model.parametros
  const msg = text.errors
  return fields.superRefine((f, ctx) => {
    const fail = (key: string, message = msg.required) =>
      ctx.addIssue({ code: 'custom', path: [key], message })
    const score = (name: string, value: string, min: number, max: number) => {
      if (!value) fail(name)
      else if (!Number.isInteger(+value) || +value < min || +value > max)
        fail(name, msg.range + min + '–' + max)
    }
    const optionalItem = (name: string, value: string) => {
      if (value === '' || value === 'no_consta') return
      score(name, value, a.item_min, a.item_max)
    }

    if (!z.iso.date().safeParse(f.date).success) fail('date')
    else if (rows.some((r, i) => (i < index && r.date >= f.date) || (i > index && r.date <= f.date)))
      fail('date', msg.order)
    if (!f.age || !Number.isInteger(+f.age) || +f.age <= 0 || +f.age > 125) fail('age', msg.age)
    if (!['mujer', 'hombre'].includes(f.sex)) fail('sex')
    if (!['bulbar', 'no_bulbar', 'desconocido'].includes(f.onset)) fail('onset')
    if (f.months_start && (!Number.isFinite(+f.months_start) || +f.months_start < 0 || +f.months_start > 240))
      fail('months_start', msg.range + '0–240')

    score('bulbar', f.bulbar, a.item_min * a.items_bulbar.length, a.item_max * a.items_bulbar.length)
    score('respiratoria', f.respiratoria,
      a.item_min * a.items_respiratoria.length, a.item_max * a.items_respiratoria.length)
    score('total', f.total, a.total_min, a.total_max)
    const rest = a.items_total.length - a.items_bulbar.length - a.items_respiratoria.length
    const extra = +f.total - +f.bulbar - +f.respiratoria
    if (f.total && f.bulbar && f.respiratoria && (extra < rest * a.item_min || extra > rest * a.item_max))
      fail('total', msg.total)

    optionalItem('q3', f.q3)
    optionalItem('r3', f.r3)
    if (f.vc) {
      if (!Number.isFinite(+f.vc) || +f.vc < vc.intento_min_pct || +f.vc > vc.intento_max_pct)
        fail('vc', msg.range + vc.intento_min_pct + '–' + vc.intento_max_pct)
      if (!vc.preferencia_tipo.some(t => t === f.type)) fail('type')
    }
    if (f.weight) {
      if (!Number.isFinite(+f.weight) || +f.weight <= peso.minimo_exclusivo) fail('weight', msg.weight)
      if (!Object.hasOwn(peso.factor_a_kg, f.unit)) fail('unit', msg.unit)
    }
  })
}

function itemValue(value: string) {
  return value === '' || value === 'no_consta' ? null : +value
}

export function asPatient(rows: FormData[]): Patient {
  const first = rows[0]
  return {
    edad: +first.age, sexo: first.sex as Patient['sexo'], inicio: first.onset as Patient['inicio'],
    meses_inicio_primera: first.months_start === '' ? null : +first.months_start,
    registros: rows.map((row): Visit => ({
      dia: (Date.parse(row.date) - Date.parse(first.date)) / 86400000,
      bulbar: +row.bulbar, respiratoria: +row.respiratoria, total: +row.total,
      items: { q3: itemValue(row.q3), q12: itemValue(row.r3) },
      vc: row.vc ? +row.vc : null, vc_tipo: row.vc ? row.type as Visit['vc_tipo'] : null,
      peso: row.weight ? +row.weight : null, peso_unidad: row.weight ? row.unit : null,
      gastrostomia: row.q5b === 'si', vni: row.vni, autoinforme: row.autoinforme,
    })),
  }
}

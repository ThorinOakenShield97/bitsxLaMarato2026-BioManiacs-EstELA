import { z } from 'zod'
import type { Patient, Visit } from '@/engine'
import type { Model } from '@/engine'
import { text } from '@/i18n/localized'

const fields = z.object({
  date: z.string(), age: z.string(), months_start: z.string(),
  bulbar: z.string(), respiratoria: z.string(), motora: z.string(),
  vc: z.string(), type: z.string(), weight: z.string(), unit: z.string(),
  q3: z.string(), q5b: z.enum(['si', 'no', 'no_consta']), r3: z.string(),
  gastrostomia: z.boolean(), vni: z.boolean(), autoinforme: z.boolean(),
})
export type FormData = z.infer<typeof fields>
export type History = { id: string; entries: FormData[] }

export const empty: FormData = {
  date: '', age: '', months_start: '', bulbar: '', respiratoria: '', motora: '',
  vc: '', type: 'FVC', weight: '', unit: 'kg', q3: 'no_consta', q5b: 'no_consta', r3: 'no_consta',
  gastrostomia: false, vni: false, autoinforme: false,
}

export function validation(model: Model, rows: FormData[], index: number) {
  const { reglas } = model.metadata
  const msg = text.errors
  return fields.superRefine((f, ctx) => {
    const fail = (key: string, message = msg.required) =>
      ctx.addIssue({ code: 'custom', path: [key], message })
    const optionalScore = (key: string, value: string, min: number, max: number) => {
      if (!value) return
      if (!Number.isInteger(+value) || +value < min || +value > max)
        fail(key, msg.range + min + '–' + max)
    }
    if (!z.iso.date().safeParse(f.date).success) fail('date')
    else if (rows.some((r, i) => (i < index && r.date >= f.date) || (i > index && r.date <= f.date)))
      fail('date', msg.order)
    if (f.age && (!Number.isInteger(+f.age) || +f.age < 0 || +f.age > 125)) fail('age', msg.age)
    if (f.months_start && (!Number.isFinite(+f.months_start) || +f.months_start < 0 || +f.months_start > 600))
      fail('months_start', msg.range + '0–600')
    if (f.months_start && rows[0].date && f.date && z.iso.date().safeParse(f.date).success) {
      const monthAtVisit = +f.months_start + (Date.parse(f.date) - Date.parse(rows[0].date)) / 86400000 / reglas.dias_por_mes
      if (monthAtVisit > 600) fail('months_start', msg.range + '0–600')
    }
    optionalScore('bulbar', f.bulbar, 0, 12)
    optionalScore('respiratoria', f.respiratoria, 0, 8)
    optionalScore('motora', f.motora, 0, 20)
    optionalScore('q3', f.q3 === 'no_consta' ? '' : f.q3, 0, 4)
    optionalScore('r3', f.r3 === 'no_consta' ? '' : f.r3, 0, 4)

    if (f.vc) {
      if (!Number.isFinite(+f.vc) || +f.vc < reglas.vc_min || +f.vc > reglas.vc_max)
        fail('vc', msg.range + reglas.vc_min + '–' + reglas.vc_max)
      if (!reglas.preferencia_vc.includes(f.type as 'FVC' | 'SVC')) fail('type')
    }
    if (f.weight) {
      const inKg = +f.weight * (f.unit === 'lb' ? 0.45359237 : 1)
      if (!Number.isFinite(inKg) || inKg < reglas.peso_min_kg || inKg > reglas.peso_max_kg)
        fail('weight', msg.range + reglas.peso_min_kg + '–' + reglas.peso_max_kg + ' kg')
      if (!['kg', 'lb'].includes(f.unit)) fail('unit')
    }
  })
}

function itemValue(value: string) {
  return value === '' || value === 'no_consta' ? null : +value
}

export function asPatient(rows: FormData[]): Patient {
  const first = rows[0]
  return {
    edad: first.age === '' ? null : +first.age,
    meses_inicio_primera: first.months_start === '' ? null : +first.months_start,
    registros: rows.map((row): Visit => ({
      dia: (Date.parse(row.date) - Date.parse(first.date)) / 86400000,
      bulbar: itemValue(row.bulbar), respiratoria: itemValue(row.respiratoria), motora: itemValue(row.motora),
      q3: itemValue(row.q3), q5b: row.q5b === 'no_consta' ? null : row.q5b === 'si',
      q12: itemValue(row.r3), gastrostomia: row.gastrostomia, vni: row.vni,
      vc: row.vc ? +row.vc : null, vc_tipo: row.vc ? row.type as Visit['vc_tipo'] : null,
      peso: row.weight ? +row.weight : null, peso_unidad: row.weight ? row.unit as Visit['peso_unidad'] : null,
      autoinforme: row.autoinforme,
    })),
  }
}

import { z } from 'zod'
import type { Item, Model, Patient, Visit } from '@/engine'
import { scale } from '@/content/portal'
import es from '@/i18n/es.json'

const fields = z.object({
  date: z.string(), age: z.string(), sex: z.string(), onset: z.string(), start: z.string(),
  mode: z.enum(['items','scores']), items: z.record(z.string(), z.string()),
  bulbar: z.string(), respiratoria: z.string(), total: z.string(),
  vc: z.string(), type: z.string(), weight: z.string(), unit: z.string(),
  gastrostomia: z.boolean(), vni: z.boolean(), autoinforme: z.boolean(),
})
export type FormData = z.infer<typeof fields>
export type History = { id: string; entries: FormData[] }
export const empty: FormData = {
  date: '', age: '', sex: '', onset: '', start: '', mode: 'items', items: {},
  bulbar: '', respiratoria: '', total: '', vc: '', type: '', weight: '', unit: '',
  gastrostomia: false, vni: false, autoinforme: false,
}
export function initial(rows: FormData[], index: number) {
  const { age, sex, onset, start } = rows[0] ?? empty
  return { ...(rows[index] ?? empty), age, sex, onset, start }
}
const days = (from: string, to: string) => (Date.parse(to) - Date.parse(from)) / 86400000
export function validation(model: Model, rows: FormData[], index: number) {
  const { alsfrs: a, capacidad_vital: vc, peso } = model.parametros
  const msg = es.errors
  return fields.superRefine((f, ctx) => {
    const fail = (key: string, message = msg.required) =>
      ctx.addIssue({ code: 'custom', path: key.split('.'), message })
    const score = (name: string, text: string, min: number, max: number) => {
      if (!text) fail(name)
      else if (!Number.isInteger(+text) || +text < min || +text > max) fail(name, msg.range + min + '–' + max)
    }
    if (!z.iso.date().safeParse(f.date).success) fail('date')
    else if (rows.some((r,i) => (i < index && r.date >= f.date) || (i > index && r.date <= f.date))) fail('date', msg.order)
    if (!f.age || !Number.isInteger(+f.age) || +f.age <= 0) fail('age', msg.age)
    if (!['mujer','hombre'].includes(f.sex)) fail('sex')
    if (!['bulbar','no_bulbar','desconocido'].includes(f.onset)) fail('onset')
    if (f.start && (!z.iso.date().safeParse(f.start).success || f.start > (index ? rows[0].date : f.date))) fail('start', msg.start)
    if (f.mode === 'items') {
      for (const { codigo } of scale.items) score('items.' + codigo, f.items[codigo], a.item_min, a.item_max)
    } else {
      score('bulbar', f.bulbar, a.item_min * a.items_bulbar.length, a.item_max * a.items_bulbar.length)
      score('respiratoria', f.respiratoria, a.item_min * a.items_respiratoria.length, a.item_max * a.items_respiratoria.length)
      score('total', f.total, a.total_min, a.total_max)
      const rest = a.items_total.length - a.items_bulbar.length - a.items_respiratoria.length
      const extra = +f.total - +f.bulbar - +f.respiratoria
      if (f.total && f.bulbar && f.respiratoria && (extra < rest * a.item_min || extra > rest * a.item_max)) fail('total', msg.total)
    }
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

export function asPatient(model: Model, rows: FormData[]): Patient {
  const f = rows[0]
  return {
    edad: +f.age, sexo: f.sex as Patient['sexo'], inicio: f.onset as Patient['inicio'],
    meses_inicio_primera: f.start ? days(f.start, f.date) / model.parametros.tiempo.dias_por_mes : null,
    registros: rows.map((r): Visit => ({
      dia: days(f.date, r.date),
      ...(r.mode === 'items' ? { items: Object.fromEntries(scale.items.map(({ codigo }) =>
        [codigo as Item, +r.items[codigo]])) } :
        { bulbar: +r.bulbar, respiratoria: +r.respiratoria, total: +r.total }),
      vc: r.vc ? +r.vc : null, vc_tipo: r.vc ? r.type as Visit['vc_tipo'] : null,
      peso: r.weight ? +r.weight : null, peso_unidad: r.weight ? r.unit : null,
      vni: r.vni, gastrostomia: r.gastrostomia, autoinforme: r.autoinforme,
    })),
  }
}

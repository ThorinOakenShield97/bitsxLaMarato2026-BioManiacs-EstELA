import { z } from 'zod'

const item = z.enum(['q1','q2','q3','q4','q5a','q5b','q6','q7','q8','q9','q10','q11','q12'])
export type Item = z.infer<typeof item>
const unit = z.enum(['kg', 'lb'])
const capacity = z.enum(['FVC', 'SVC'])
const enabled = z.literal(true)
const positive = z.number().positive()

// Las variantes de algoritmo no soportadas se rechazan durante la carga.
export const parameters = z.object({
  tiempo: z.object({
    dias_por_mes: positive, horizonte_max_meses: z.int().positive(), dia_primera_visita: z.number(),
  }),
  aplicabilidad: z.object({
    gastrostomia_q3_max: z.number(), gastrostomia_si_q5b_informado: z.boolean(),
    gastrostomia_si_casilla: z.boolean(), vni_r3_max: z.number(), vni_si_casilla: z.boolean(),
    marcas_antes_de_promediar: enabled, absorbente: enabled,
  }),
  alsfrs: z.object({
    items: z.array(item).nonempty(), item_min: z.int(), item_max: z.int(),
    items_bulbar: z.array(item).nonempty(), items_respiratoria: z.array(item).nonempty(),
    items_total: z.array(z.union([item, z.literal('q5')])).nonempty(),
    q5_orden: z.array(z.enum(['q5a', 'q5b'])).nonempty(),
    total_min: z.number(), total_max: z.number(), agregado_mismo_dia: z.literal('media'),
  }).refine(p => p.item_min <= p.item_max && p.total_min <= p.total_max &&
    new Set(p.items).size === item.options.length && p.items.length === item.options.length),
  capacidad_vital: z.object({
    intento_min_pct: z.number(), intento_max_pct: z.number(),
    agregado_intentos: z.literal('max'), agregado_mismo_dia_y_tipo: z.literal('max'),
    ventana_dias: positive, preferencia_tipo: z.tuple([capacity, capacity]),
  }).refine(p => p.intento_min_pct <= p.intento_max_pct && p.preferencia_tipo[0] !== p.preferencia_tipo[1]),
  peso: z.object({
    minimo_exclusivo: z.number(), unidades: z.record(z.string(), unit),
    factor_a_kg: z.record(unit, positive), unidad_si_ninguna: unit, desempate_unidad: unit,
    agregado_mismo_dia: z.literal('media'), salto_max_relativo: positive,
    ventana_dias: positive, factor_porcentaje: positive,
  }),
  inicio_sintomas: z.object({ dia_inicio_min: z.number(), dia_inicio_max: z.number() })
    .refine(p => p.dia_inicio_min <= p.dia_inicio_max),
  dfs: z.object({ puntuacion_max: positive, meses_min_exclusivo: z.number() }),
  pendientes: z.object({
    ventana_meses: positive, ventana_dias: positive, minimo_medidas: z.int().positive(),
    minimo_dias_entre_extremos: positive, extremos_incluidos: enabled,
  }),
  softmax: z.object({ restar_max_con_cero: enabled }),
})
export type Parameters = z.infer<typeof parameters>

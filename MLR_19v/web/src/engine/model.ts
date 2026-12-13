import { parameters } from './parameters'
import { z } from 'zod'

const causes = ['solo_gastrostomia', 'solo_vni', 'ambos', 'muerte'] as const
export type Cause = typeof causes[number]
const continuous = z.enum([
  'bulbar', 'respiratoria', 'vc', 'peso_pct_cambio', 'dfs',
  'pend_bulbar', 'pend_vc', 'edad', 'meses_desde_inicio',
])
export type Continuous = z.infer<typeof continuous>

const variable = z.discriminatedUnion('tipo', [
  z.object({ tipo: z.literal('intercepto'), nombre: z.literal('const'), valor: z.number() }),
  z.object({ tipo: z.literal('indicador'), nombre: z.string(), de: continuous }),
  z.object({
    tipo: z.literal('continua'), nombre: continuous, mediana_imputacion: z.number(),
    p1: z.number(), p99: z.number(),
  }),
  z.object({ tipo: z.literal('binaria'), nombre: z.enum(['sexo_mujer', 'vc_SVC']) }),
  z.object({ tipo: z.literal('dummy'), nombre: z.enum(['inicio_bulbar', 'inicio_desconocido']) }),
  z.object({ tipo: z.literal('horizonte'), nombre: z.enum(['s', 's2']) }),
])

const warningCodes = z.enum([
  'no_aplica', 'sin_dfs', 'fuera_rango', 'dato_antiguo', 'pendiente_no_calculable',
  'autoinforme', 'inicio_no_plausible', 'peso_salto_descartado',
])

const schema = z.object({
  version: z.string().min(1),
  sha256: z.string().regex(/^[a-f0-9]{64}$/),
  categorias: z.array(z.enum(['sin_evento', ...causes])).refine(values =>
    values.join() === ['sin_evento', ...causes].join()),
  categoria_referencia: z.literal('sin_evento'),
  variables: z.array(variable),
  indicadores_ausente: z.array(z.string()),
  coeficientes: z.record(z.enum(causes), z.record(z.string(), z.number())),
  horizonte: z.object({
    forma: z.literal('cuadratico'), centrado: z.literal(false), escalado: z.literal(false),
    valores_s: z.array(z.int().positive()).min(1),
  }),
  referencia_contribuciones: z.object({
    sexo_mujer: z.number(), vc_tipo: z.enum(['FVC', 'SVC']),
    inicio: z.enum(['bulbar', 'no_bulbar', 'desconocido']), indicadores: z.number(),
  }),
  parametros: parameters,
  avisos: z.array(z.object({
    codigo: warningCodes, texto: z.object({ es: z.string().min(1), ca: z.string().min(1) }),
  })).refine(list => list.length === warningCodes.options.length &&
    new Set(list.map(a => a.codigo)).size === warningCodes.options.length),
}).refine(m => {
  const months = m.horizonte.valores_s
  return months.length === m.parametros.tiempo.horizonte_max_meses && months.every((s, i) => s === i + 1)
}, 'Horizonte incoherente').refine(m => {
  const names = m.variables.map(v => v.nombre)
  const expected = ['const', ...m.indicadores_ausente, ...continuous.options,
    'sexo_mujer', 'vc_SVC', 'inicio_bulbar', 'inicio_desconocido', 's', 's2']
  return new Set(names).size === names.length && names.length === expected.length &&
    names.every((name, i) => name === expected[i]) &&
    m.variables.every(v => (v.tipo !== 'indicador' || v.nombre === v.de + '_ausente') &&
      (v.tipo !== 'continua' || v.p1 <= v.p99)) &&
    causes.every(c => Object.keys(m.coeficientes[c]).length === names.length &&
      names.every(name => Object.hasOwn(m.coeficientes[c], name)))
}, 'Variables y coeficientes incoherentes')

export type Model = z.infer<typeof schema>
export type Variable = Model['variables'][number]

/** Verifica los bytes originales antes de decodificar. El hash interno identifica el modelo. */
export async function loadModel(bytes: Uint8Array | ArrayBuffer, checksum: string): Promise<Model> {
  const match = /^([a-f0-9]{64}) {2}modelo_web\.json\n$/.exec(checksum)
  if (!match) throw new Error('Formato SHA-256 incorrecto')
  const original = new Uint8Array(bytes)
  const digest = await crypto.subtle.digest('SHA-256', original)
  const hash = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('')
  if (hash !== match[1]) throw new Error('SHA-256 del archivo incorrecto')
  return schema.parse(JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(original)))
}

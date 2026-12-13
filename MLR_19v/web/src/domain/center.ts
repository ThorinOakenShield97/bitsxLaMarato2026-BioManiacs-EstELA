import Ajv2020 from 'ajv/dist/2020'
import addFormats from 'ajv-formats'
import type { Cause, Offsets } from '@/engine'
import schema from '../../model/perfiles_centro/esquema_perfil_centro.json'
import checksum from '../../model/modelo_web.json.sha256?raw'
import es from '@/i18n/es.json'
import ca from '@/i18n/ca.json'

const rules = schema['x-reglas-validacion']
const messages = schema['x-mensajes-rechazo']
const markers = schema['x-formato-marcadores']
const validator = new Ajv2020({strictSchema:false, ownProperties:true})
addFormats(validator)
export interface Center {
  nombre: string
  fecha: string
  etiqueta: string
  delta: Offsets
  eventos_12m: Record<Cause, number|string>
  n_pacientes: number
  modelo_sha256_bytes: string
}
const check = validator.compile<Center>(schema)
export type Rejection = { codigo: keyof typeof messages; valores: Record<string,string|number> }
type Result = { ok: true; profile: Center } | { ok:false; reasons: Rejection[] }

export function validateProfile(data: unknown): Result {
  if (!check(data)) {
    const issue = check.errors?.[0]
    const path = issue?.params.missingProperty ?? issue?.instancePath
    return { ok:false, reasons:[{ codigo:'formato', valores:{detalle:path || 'JSON'} }] }
  }
  const reasons: Rejection[] = []
  if (data.modelo_sha256_bytes !== checksum.split(' ')[0]) reasons.push({codigo:'sha256', valores:{}})
  for (const causa of schema.properties.delta.required as Cause[]) {
    const delta = data.delta[causa]
    const eventos = data.eventos_12m[causa]
    if (Math.abs(delta) > rules.delta_max_abs) reasons.push({
      codigo:'delta', valores:{causa,delta,delta_max:rules.delta_max_abs},
    })
    if (delta !== 0 && (typeof eventos !== 'number' || eventos < rules.eventos_min_por_causa_recalibrada))
      reasons.push({codigo:'eventos', valores:{causa,eventos,eventos_min:rules.eventos_min_por_causa_recalibrada}})
  }
  if (data.n_pacientes < rules.n_min) reasons.push({codigo:'n',valores:{n:data.n_pacientes,n_min:rules.n_min}})
  return reasons.length ? {ok:false,reasons} : {ok:true,profile:data}
}

export function formatRejection({codigo,valores}: Rejection, lang: 'es'|'ca') {
  return messages[codigo][lang].replace(/\{(\w+)\}/g, (_, key: keyof typeof markers) => {
    const v = valores[key]
    if (key === 'causa') return schema['x-nombres-causa'][lang][v as Cause]
    if (key === 'detalle' && v === 'JSON') return (lang === 'ca' ? ca : es).center.error
    if (typeof v === 'string') return v
    const format = markers[key]
    const digits = 'decimales' in format ? format.decimales : 0
    return new Intl.NumberFormat(lang === 'ca' ? 'ca-ES' : 'es-ES', {
      minimumFractionDigits:digits, maximumFractionDigits:digits,
      signDisplay:'signo' in format && format.signo === 'siempre' ? 'always' : 'auto',
    }).format(v)
  })
}

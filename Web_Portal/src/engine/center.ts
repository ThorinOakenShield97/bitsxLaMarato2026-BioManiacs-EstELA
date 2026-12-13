import { z } from 'zod'
import { calculateCurves } from './calculation'
import { FEATURE_NAMES, type Model } from './model'

const events = ['sin_evento','solo_gastrostomia','solo_vni','ambos','muerte'] as const
const minimum = 20
const maxPatients = 5000

export interface CenterProfile {
  formato: 'ela-m3-perfil-1'
  modelo: string
  sintetico: boolean
  pacientes: number
  eventos: number[]
  delta: number[]
}

const patient = z.strictObject({
  id: z.number().int().positive(),
  edad: z.number().nullable(), meses_inicio: z.number().nullable(),
  bulbar: z.number().nullable(), respiratoria: z.number().nullable(), motora: z.number().nullable(),
  vc: z.number().nullable(), cambio_peso: z.number().nullable(),
  dias: z.number().positive(), evento: z.enum(events),
})
const cohort = z.strictObject({
  formato: z.literal('ela-m3-datos-1'), sintetico: z.boolean(),
  pacientes: z.array(patient).min(minimum).max(maxPatients),
})
type RecordRow = z.infer<typeof patient>
type Observation = { row: RecordRow; months: number }
export type TrainingData = { records: Observation[]; counts: number[]; synthetic: boolean; excluded: number }
export type Issue = 'invalid' | 'duplicate' | 'few' | 'events' | 'limit' | 'profile' | 'file'
export class CenterError extends Error {
  constructor(public code: Issue, public detail = '') { super(code) }
}

export function readCenter(input: unknown, model: Model): TrainingData | CenterProfile {
  if (input && typeof input === 'object' && 'formato' in input && input.formato === 'ela-m3-perfil-1') {
    const parsed = z.strictObject({
      formato: z.literal('ela-m3-perfil-1'), modelo: z.literal(model.sha256), sintetico: z.boolean(),
      pacientes: z.number().int().min(minimum).max(maxPatients),
      eventos: z.array(z.number().int().nonnegative()).length(4),
      delta: z.array(z.number().min(-1.5).max(1.5)).length(4),
    }).safeParse(input)
    if (!parsed.success) throw new CenterError('profile')
    const p = parsed.data
    if (p.eventos.reduce((sum,n)=>sum+n,0)>p.pacientes || !p.eventos.some(n=>n>=minimum)
      || p.delta.some((d,i)=>d!==0 && p.eventos[i]<minimum)) throw new CenterError('profile')
    return p
  }
  const parsed = cohort.safeParse(input)
  if (!parsed.success) {
    const path = parsed.error.issues[0].path
    throw new CenterError('invalid', path.join('.'))
  }
  const seen = new Set<number>()
  const records: Observation[] = []
  const counts = [0,0,0,0]
  parsed.data.pacientes.forEach((row,i)=>{
    const location = 'pacientes['+i+']'
    if (seen.has(row.id)) throw new CenterError('duplicate',location)
    seen.add(row.id)
    for (const {id,min,max} of model.metadata.variables) {
      const n = row[id]
      if (n != null && (n<min || n>max)) throw new CenterError('invalid',location+'.'+id)
    }
    if (FEATURE_NAMES.every(k=>row[k] == null)) throw new CenterError('invalid',location)
    const t = row.dias / model.metadata.reglas.dias_por_mes
    const cause = events.indexOf(row.evento)
    // Only completed event-free months contribute before censoring.
    const months = Math.min(12,cause ? Math.ceil(t) : Math.floor(t))
    if (months < 1) return
    if (cause && t<=12) counts[cause-1]++
    records.push({row,months})
  })
  if (records.length < minimum) throw new CenterError('few')
  if (!counts.some(n=>n>=minimum)) throw new CenterError('events')
  return { records, counts, synthetic:parsed.data.sintetico, excluded:seen.size-records.length }
}

// Fit constant multinomial intercepts by iterative proportional fitting.
// The no-event class and underrepresented causes form the fixed reference.
export async function trainCenter(model: Model, data: TrainingData, signal: AbortSignal): Promise<CenterProfile> {
  const base = { ...model, center: undefined }
  const hazards: number[][] = []
  for (let i=0; i<data.records.length; i++) {
    if (i%50===0) {
      await new Promise(resolve=>setTimeout(resolve,0))
      signal.throwIfAborted()
    }
    const {row,months} = data.records[i]
    const curves = calculateCurves(base,{ ...row, vc_tipo:null })
    hazards.push(...curves.p_por_mes.slice(0,months))
  }
  const targets = data.counts.map(n=>n>=minimum ? n : 0)
  const reference = hazards.length - targets.reduce((a,b)=>a+b,0)
  if (reference<=0) throw new CenterError('limit')
  const delta = [0,0,0,0]
  for (let step=0; step<100; step++) {
    const weights = delta.map(d=>Math.exp(d))
    const expected = [0,0,0,0]
    for (const h of hazards) {
      let total = h[0]
      for (let k=0;k<4;k++) total += h[k+1]*weights[k]
      for (let k=0;k<4;k++) if (targets[k]) expected[k] += h[k+1]*weights[k]/total
    }
    const expectedRef = hazards.length - expected.reduce((a,b)=>a+b,0)
    const updates = targets.map((n,k)=>n ? Math.log(n/expected[k])-Math.log(reference/expectedRef) : 0)
    if (updates.every(d=>Math.abs(d)<1e-7)) {
      if (delta.some(d=>Math.abs(d)>1.5)) throw new CenterError('limit')
      return {formato:'ela-m3-perfil-1', modelo:model.sha256, sintetico:data.synthetic,
        pacientes:data.records.length, eventos:data.counts, delta}
    }
    updates.forEach((d,k)=>{ delta[k]+=d })
  }
  throw new CenterError('limit')
}

// Fictional rows with known follow-up. No records are taken from the user's session.
export function exampleCohort() {
  return { formato:'ela-m3-datos-1', sintetico:true, pacientes:Array.from({length:300},(_,i)=>{
    const n = i*73%300
    const cause = n<30 ? 0 : n<135 ? 1 : n<215 ? 2 : n<275 ? 3 : 4
    return {id:i+1,edad:65+i%5,meses_inicio:12+i%3,bulbar:7,respiratoria:7,motora:11,
      vc:77+i%5,cambio_peso:-7.1,dias:cause ? 31+(i*19)%290 : 366,evento:events[cause]}
  })}
}

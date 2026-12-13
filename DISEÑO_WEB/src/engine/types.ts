import type { Cause, Continuous, Feature } from './model'

export type Onset = 'bulbar' | 'no_bulbar' | 'desconocido'
export interface Visit {
  dia: number
  bulbar: number | null
  respiratoria: number | null
  motora: number | null
  q3?: number | null
  q5b?: boolean | null
  q12?: number | null
  gastrostomia?: boolean
  vni?: boolean
  vc?: number | null
  vc_tipo?: 'FVC' | 'SVC' | null
  peso?: number | null
  peso_unidad?: 'kg' | 'lb' | null
  autoinforme?: boolean
}

export interface Patient {
  edad: number | null
  meses_inicio_primera: number | null
  registros: Visit[]
}

export interface DerivedFeatures extends Record<Feature, number | null> {
  vc_tipo: 'FVC' | 'SVC' | null
}

export interface Curves {
  eta_por_mes: number[][]
  p_por_mes: number[][]
  S: number[]
  cif: number[][]
  p_respiracion_antes_o_a_la_vez: number[]
}

export type Horizon = number
export interface Contribution { variable: string; valor: number }
export interface ChangeExplanation { total: number; por_variable: Record<string, number> }
export type Offsets = Readonly<Record<Cause, number>>

type Assessment = {
  indice_visita: number
  dia: number
  visita_agregada: Visit
  variables_derivadas: DerivedFeatures
  aplica: boolean
  avisos: Warning[]
}

export type Warning =
  | { codigo: 'no_aplica'; detalle: 'gastrostomia' | 'ventilacion' | 'evento_en_visita_anterior' }
  | { codigo: 'autoinforme' | 'sin_dato'; variable?: Continuous }
  | { codigo: 'dato_antiguo'; variable: 'vc' | 'peso' }
  | { codigo: 'cambio_peso_descartado' }
  | { codigo: 'fuera_rango'; variable: Continuous; valor: number; minimo: number; maximo: number }

export type Prediction = Assessment & (({ aplica: true } & Curves) | { aplica: false })
export type QualityReport = Array<Assessment & { ausentes: Continuous[]; imputadas: Continuous[] }>

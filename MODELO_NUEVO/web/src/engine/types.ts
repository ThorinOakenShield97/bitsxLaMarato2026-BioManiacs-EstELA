import type { Cause, Continuous } from './model'

import type { Item } from './parameters'
export type { Item } from './parameters'
export type Onset = 'bulbar' | 'no_bulbar' | 'desconocido'
export interface Visit {
  dia: number
  items?: Partial<Record<Item, number | null>>
  bulbar?: number | null
  respiratoria?: number | null
  total?: number | null
  gastrostomia?: boolean
  vni?: boolean
  vc?: number | null
  vc_intentos?: (number | null)[]
  vc_tipo?: 'FVC' | 'SVC' | null
  peso?: number | null
  peso_unidad?: string | null
  autoinforme?: boolean
}

export interface Patient {
  edad: number | null
  sexo: 'mujer' | 'hombre' | null
  inicio: Onset | 'limb and bulbar' | null
  meses_inicio_primera: number | null
  registros: Visit[]
}

export interface DerivedFeatures extends Record<Continuous, number | null> {
  inicio_bulbar: Onset
  sexo_mujer: number | null
  vc_tipo: 'FVC' | 'SVC' | null
}

export interface DesignVector {
  nombres_diseno: string[]
  diseno_por_mes: number[][]
}

export interface Curves extends DesignVector {
  eta_por_mes: number[][]
  p_por_mes: number[][]
  S: number[]
  cif: number[][]
  p_respiracion_antes_o_a_la_vez: number[]
}

export type Horizon = number
export interface Contribution { variable: string; valor: number }
export interface ChangeExplanation { total: number; por_variable: Record<string, number> }

/** Ajuste del intercepto por causa, constante para todos los meses. */
export type Offsets = Readonly<Record<Cause, number>>

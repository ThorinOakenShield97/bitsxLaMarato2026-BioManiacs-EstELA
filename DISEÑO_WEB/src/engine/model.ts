import type { CenterProfile } from './center'
export const FEATURE_NAMES = ['edad', 'meses_inicio', 'bulbar', 'respiratoria', 'motora', 'vc', 'cambio_peso'] as const
export const LABELS = ['sin_evento', 'gastrostomia', 'ventilacion', 'ambas', 'muerte'] as const

export type Feature = typeof FEATURE_NAMES[number]
export type XgbLabel = typeof LABELS[number]
export type Cause = 'solo_gastrostomia' | 'solo_vni' | 'ambos' | 'muerte'
export type Continuous = Feature

export interface XgbConfig {
  features: string[]
  labels: string[]
  median: number[]
  indicators: number[]
  mean: number[]
  scale: number[]
  thresholds_6m: number[]
}

export interface Tree {
  left_children: number[]
  right_children: number[]
  split_indices: number[]
  split_conditions: number[]
  default_left: number[]
}

export interface Booster {
  learner: {
    learner_model_param: { base_score: string; num_class: string; num_feature: string }
    objective: { name: string }
    gradient_booster: { model: { trees: Tree[]; tree_info: number[] } }
  }
}

export interface Model {
  center?: CenterProfile
  version: string
  nombre: string
  sha256: string
  categorias: ['sin_evento', ...Cause[]]
  horizonte: { valores_s: number[] }
  config: XgbConfig
  booster: Booster
  metadata: {
    nombre: string
    version: string
    sha256_modelo_json: string
    variables: { id: Feature; min: number; max: number; unidad: string }[]
    reglas: {
      dias_por_mes: number
      horizontes_meses: number[]
      horizonte_curva_meses: number
      ventana_vc_dias: number
      vc_min: number
      vc_max: number
      preferencia_vc: ('FVC' | 'SVC')[]
      ventana_peso_dias: number
      peso_min_kg: number
      peso_max_kg: number
      cambio_peso_max_pct: number
      elegibilidad: {
        q3_gastrostomia_menor_igual: number
        q12_ventilacion_menor_igual: number
        q5b_positivo: boolean
        gastrostomia_registrada: boolean
        ventilacion_registrada: boolean
        absorbente: boolean
      }
    }
    cohorte: Record<string, string | number | boolean>
  }
  metricas: {
    validacion: string
    horizonte_principal_meses: number
    visitas_evaluables: number
    personas: number
    auc_macro_ovr: number
    auc_gastrostomia_primero: number
    auc_ventilacion_primero: number
    brier_multiclase: number
    validacion_externa: boolean
    nota: string
  }
}

export type Variable = Model['metadata']['variables'][number]

function finiteArray(value: unknown, length?: number): value is number[] {
  return Array.isArray(value) && (length === undefined || value.length === length) &&
    value.every(n => typeof n === 'number' && Number.isFinite(n))
}

/** Verifica el artefacto convertido y sus bytes antes de habilitar predicciones. */
export async function loadModel(
  bytes: Uint8Array | ArrayBuffer,
  checksum: string,
  config: XgbConfig,
  metadata: Model['metadata'],
  metricas: Model['metricas'],
): Promise<Model> {
  const match = /^([a-f0-9]{64}) {2}model\.json\n$/.exec(checksum)
  if (!match) throw new Error('Formato SHA-256 incorrecto')
  const original = new Uint8Array(bytes)
  const digest = await crypto.subtle.digest('SHA-256', original)
  const hash = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('')
  if (hash !== match[1]) throw new Error('SHA-256 del modelo XGBoost incorrecto')
  if (metadata.sha256_modelo_json !== hash) throw new Error('La huella del manifiesto no coincide')

  const booster = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(original)) as Booster
  const configLength = FEATURE_NAMES.length
  const features = config.features
  const trees = booster.learner?.gradient_booster?.model?.trees
  const treeInfo = booster.learner?.gradient_booster?.model?.tree_info
  const baseScore = JSON.parse(booster.learner?.learner_model_param?.base_score ?? '[]') as unknown
  if (features?.join() !== FEATURE_NAMES.join() || config.labels?.join() !== LABELS.join() ||
      !finiteArray(config.median, configLength) || !finiteArray(config.mean, 14) ||
      !finiteArray(config.scale, 14) || config.scale.some(x => x === 0) ||
      !Array.isArray(config.indicators) || config.indicators.join() !== '0,1,2,3,4,5,6' ||
      !finiteArray(baseScore, LABELS.length) || !Array.isArray(trees) || trees.length !== 500 ||
      !Array.isArray(treeInfo) || treeInfo.length !== trees.length ||
      trees.some(tree => !finiteArray(tree.left_children) ||
        !finiteArray(tree.right_children, tree.left_children.length) ||
        !finiteArray(tree.split_indices, tree.left_children.length) ||
        !finiteArray(tree.split_conditions, tree.left_children.length) ||
        !finiteArray(tree.default_left, tree.left_children.length))) {
    throw new Error('El artefacto XGBoost no coincide con el contrato de entrada esperado')
  }

  const categorias: Model['categorias'] = ['sin_evento', 'solo_gastrostomia', 'solo_vni', 'ambos', 'muerte']
  return {
    version: metadata.version, nombre: metadata.nombre, sha256: hash,
    categorias, horizonte: { valores_s: Array.from({ length: 12 }, (_, i) => i + 1) },
    config, booster, metadata, metricas,
  }
}

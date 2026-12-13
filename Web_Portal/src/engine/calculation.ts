import { FEATURE_NAMES, LABELS, type Model } from './model'
import type { Curves, DerivedFeatures } from './types'

function finiteOrMissing(value: number | null) {
  return value == null || !Number.isFinite(value)
}

function xgbFeatures(model: Model, derived: DerivedFeatures, month: number) {
  const { config } = model
  const raw = FEATURE_NAMES.map(key => derived[key])
  const missing = raw.map(finiteOrMissing)
  const imputed = raw.map((value, i) => missing[i] ? config.median[i] : value!)
  const indicators = config.indicators.map(i => Number(missing[i]))
  const standard = [...imputed, ...indicators].map((value, i) => (value - config.mean[i]) / config.scale[i])
  const t = month / 12
  return [...standard, t, t * t]
}

function treeValue(tree: Model['booster']['learner']['gradient_booster']['model']['trees'][number], features: number[]) {
  let node = 0
  while (tree.left_children[node] >= 0) {
    const feature = tree.split_indices[node]
    const value = features[feature]
    const left = Number.isNaN(value)
      ? tree.default_left[node] !== 0
      : value < tree.split_conditions[node]
    node = left ? tree.left_children[node] : tree.right_children[node]
  }
  return tree.split_conditions[node]
}

function softmax(logits: number[]) {
  const maximum = Math.max(...logits)
  const exponents = logits.map(value => Math.exp(value - maximum))
  const sum = exponents.reduce((total, value) => total + value, 0)
  return exponents.map(value => value / sum)
}

function scoresForMonth(model: Model, features: number[]) {
  const base = JSON.parse(model.booster.learner.learner_model_param.base_score) as number[]
  const margins = [...base]
  const { trees, tree_info: groups } = model.booster.learner.gradient_booster.model
  trees.forEach((tree, i) => { margins[groups[i]] += treeValue(tree, features) })
  model.center?.delta.forEach((offset,i)=>{ margins[i+1] += offset })
  return { margins, probabilities: softmax(margins) }
}

/** Ejecuta el artefacto XGBoost convertido desde el JSON oficial del booster. */
export function calculateCurves(model: Model, derived: DerivedFeatures): Curves {
  const eta_por_mes: number[][] = []
  const p_por_mes: number[][] = []
  const S: number[] = []
  const cif: number[][] = []
  const respiratory: number[] = []
  let survival = 1
  let cumulative = LABELS.slice(1).map(() => 0)

  for (let month = 1; month <= model.metadata.reglas.horizonte_curva_meses; month++) {
    const features = xgbFeatures(model, derived, month)
    const { margins, probabilities } = scoresForMonth(model, features)
    eta_por_mes.push(margins)
    p_por_mes.push(probabilities)
    LABELS.slice(1).forEach((_, i) => { cumulative[i] += survival * probabilities[i + 1] })
    survival *= probabilities[0]
    S.push(survival)
    cif.push([...cumulative])
    respiratory.push(cumulative[1] + cumulative[2])
  }
  return { eta_por_mes, p_por_mes, S, cif, p_respiracion_antes_o_a_la_vez: respiratory }
}

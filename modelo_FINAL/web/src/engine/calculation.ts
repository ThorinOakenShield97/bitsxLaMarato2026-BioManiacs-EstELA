import type { Cause, Model, Variable } from './model'
import type { ChangeExplanation, Offsets, Contribution, Curves, DerivedFeatures, DesignVector, Horizon } from './types'

function valueOf(model: Model, v: Variable, s: number, d?: DerivedFeatures): number {
  const ref = model.referencia_contribuciones
  switch (v.tipo) {
    case 'intercepto': return v.valor
    case 'indicador': return d ? Number(d[v.de] === null) : ref.indicadores
    case 'continua': return d?.[v.nombre] ?? v.mediana_imputacion
    case 'binaria':
      if (v.nombre === 'sexo_mujer') return d?.sexo_mujer ?? ref.sexo_mujer
      return Number((d ? d.vc_tipo : ref.vc_tipo) === 'SVC')
    case 'dummy':
      return Number((d ? d.inicio_bulbar : ref.inicio) ===
        (v.nombre === 'inicio_bulbar' ? 'bulbar' : 'desconocido'))
    case 'horizonte': return v.nombre === 's' ? s : s * s
  }
}

/** Diseño en el orden de las columnas exportadas, una fila por mes. */
export function buildDesign(model: Model, derived: DerivedFeatures): DesignVector {
  return {
    nombres_diseno: model.variables.map(v => v.nombre),
    diseno_por_mes: model.horizonte.valores_s.map(s =>
      model.variables.map(v => valueOf(model, v, s, derived))),
  }
}

/** Probabilidad mensual condicional. La primera columna es sin_evento. */
function softmax(eta: number[]) {
  const logits = [0, ...eta]
  const max = Math.max(...logits)
  const weights = logits.map(x => Math.exp(x - max))
  const denominator = weights.reduce((sum, w) => sum + w, 0)
  return weights.map(w => w / denominator)
}

/** Cálculo interno para una visita cuya aplicabilidad se ha verificado. */
export function calculateCurves(model: Model, derived: DerivedFeatures, offsets?: Offsets): Curves {
  const design = buildDesign(model, derived)
  const causes = model.categorias.slice(1) as Cause[]
  const eta_por_mes = design.diseno_por_mes.map(row => causes.map(cause => {
    const eta = row.reduce((sum, x, j) => sum + x * model.coeficientes[cause][design.nombres_diseno[j]], 0)
    return offsets && offsets[cause] !== 0 ? eta + offsets[cause] : eta
  }))
  const p_por_mes = eta_por_mes.map(softmax)
  let survival = 1
  let cumulative = causes.map(() => 0)
  const S: number[] = []
  const cif = p_por_mes.map(p => {
    cumulative = cumulative.map((previous, k) => previous + survival * p[k + 1])
    survival *= p[0]
    S.push(survival)
    return cumulative
  })
  const respiratory = causes.indexOf('solo_vni')
  const both = causes.indexOf('ambos')
  return {
    ...design, eta_por_mes, p_por_mes, S, cif,
    p_respiracion_antes_o_a_la_vez: cif.map(row => row[respiratory] + row[both]),
  }
}

function differences(model: Model, current: DesignVector, cause: Cause, horizon: Horizon, previous?: DesignVector) {
  const month = model.horizonte.valores_s.indexOf(horizon)
  if (month < 0) throw new RangeError('Horizonte fuera del modelo')
  const result: Contribution[] = []
  model.variables.forEach((v, j) => {
    if (v.tipo === 'horizonte' || v.tipo === 'intercepto') return
    const base = previous ? previous.diseno_por_mes[month][j] : valueOf(model, v, horizon)
    const valor = model.coeficientes[cause][v.nombre] * (current.diseno_por_mes[month][j] - base)
    if (valor !== 0) result.push({ variable: v.nombre, valor })
  })
  return result
}

/** Diferencias frente a la referencia en la escala del predictor lineal. */
export function contributions(model: Model, prediction: Curves, cause: Cause, horizon: Horizon) {
  return differences(model, prediction, cause, horizon)
}

/** Cambio B menos A al mismo horizonte, desglosado por variable. */
export function explainChange(model: Model, a: Curves, b: Curves, cause: Cause, horizon: Horizon): ChangeExplanation {
  const changes = differences(model, b, cause, horizon, a)
  return {
    total: changes.reduce((sum, c) => sum + c.valor, 0),
    por_variable: Object.fromEntries(changes.map(c => [c.variable, c.valor])),
  }
}

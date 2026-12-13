import { expect, test } from 'vitest'
import { predictAllVisits, contributions, explainChange, type Cause } from '@/engine'
import { cases, model, manifest } from './fixtures'
import { Comparison } from './compare'

test('el índice contiene exactamente todos los casos y visitas', () => {
  expect(cases.length).toBeGreaterThan(0)
  expect(cases).toHaveLength(manifest.n_pacientes)
  expect(cases.map(p => ({ id: p.id, descripcion: p.descripcion, n_visitas: p.visitas.length })))
    .toEqual([...manifest.pacientes].sort((a, b) => a.id.localeCompare(b.id)))
  expect(cases.every(p => p.sintetico)).toBe(true)
  const visits = cases.flatMap(p => p.visitas)
  expect(visits).toHaveLength(manifest.n_visitas)
  expect(visits.filter(v => v.aplica)).toHaveLength(manifest.n_visitas_que_aplican)
})

test('equivalencia completa desde los registros originales', () => {
  const stats = new Comparison()
  const causes = model.categorias.slice(1) as Cause[]
  const horizon = model.parametros.tiempo.horizonte_max_meses
  for (const patient of cases) {
    const predictions = predictAllVisits(model, patient.entrada)
    const actual = predictions.map(v => {
      if (!v.aplica) return v
      const contribuciones = Object.fromEntries(causes.map(cause => [
        cause, Object.fromEntries(contributions(model, v, cause, horizon).map(c => [c.variable, c.valor])),
      ]))
      return { ...v, contribuciones }
    })
    stats.check(actual, patient.visitas, patient.id + '.visitas')
    const [a, b] = predictions
    const change = a?.aplica && b?.aplica
      ? Object.fromEntries(causes.map(c => [c, explainChange(model, a, b, c, horizon)]))
      : null
    stats.check(change, patient.delta_eta_visita0_a_1, patient.id + '.delta_eta_visita0_a_1')
  }
  console.info('Golden', {
    pacientes: cases.length, visitas: manifest.n_visitas, aplicables: manifest.n_visitas_que_aplican,
    valores: stats.count, diferenciaMaxima: stats.maximum, ubicacion: stats.location,
  })
})

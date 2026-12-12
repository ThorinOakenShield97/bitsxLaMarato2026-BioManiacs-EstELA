import { expect, test } from 'vitest'
import { contributions, explainChange, type Cause } from '@/engine'
import { calculateCurves } from '@/engine/calculation'
import { cases, model, manifest } from './fixtures'
import { Comparison } from './compare'

test('el índice contiene exactamente todos los casos y visitas', () => {
  expect(cases.length).toBeGreaterThan(0)
  expect(cases).toHaveLength(manifest.n_pacientes)
  expect(cases.map(p => ({ id: p.id, n_visitas: p.visitas.length })))
    .toEqual([...manifest.pacientes].sort((a, b) => a.id.localeCompare(b.id)))
  expect(cases.every(p => p.sintetico)).toBe(true)
  const visits = cases.flatMap(p => p.visitas)
  expect(visits).toHaveLength(manifest.n_visitas)
  expect(visits.filter(v => v.aplica)).toHaveLength(manifest.n_visitas_que_aplican)
})

test('equivalencia parcial desde las variables derivadas golden', () => {
  const stats = new Comparison()
  const causes = model.categorias.slice(1) as Cause[]
  const horizon = model.reglas.horizonte_max_meses
  for (const patient of cases) {
    const predictions = patient.visitas.map(visit => {
      const { aplica, variables_derivadas, indice_visita, dia, visita_agregada, avisos, ...expected } = visit
      if (!aplica) return null
      const curves = calculateCurves(model, variables_derivadas)
      const contribuciones = Object.fromEntries(causes.map(cause => [
        cause, Object.fromEntries(contributions(model, curves, cause, horizon).map(c => [c.variable, c.valor])),
      ]))
      stats.check({ ...curves, contribuciones }, expected, patient.id + '.visitas[' + indice_visita + ']')
      return curves
    })
    const [a, b] = predictions
    if (a && b) {
      const change = Object.fromEntries(causes.map(c => [c, explainChange(model, a, b, c, horizon)]))
      stats.check(change, patient.delta_eta_visita0_a_1, patient.id + '.delta_eta_visita0_a_1')
    } else {
      expect(patient.delta_eta_visita0_a_1).toBeNull()
    }
  }
  console.info('Parcial, desde derivadas', stats)
})

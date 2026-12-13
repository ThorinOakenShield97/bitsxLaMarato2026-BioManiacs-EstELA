import { expect, test } from 'vitest'
import { demos, familyMonths, finalMonth } from '@/content/portal'
import { familyAction, frequency, allocate, probabilities } from '@/domain/display'
import { predictAllVisits } from '@/engine'
import { model } from '../engine/fixtures'

test('el mensaje familiar se activa en el límite exacto, antes del redondeo', () => {
  expect(familyAction(0.20)).toBe(false)
  expect(familyAction(0.29999)).toBe(false)
  expect(familyAction(0.30)).toBe(true)
  expect(frequency(0.00499)).toBe(0)
  expect(frequency(0.005)).toBe(1)
})

test('mayor resto y desempate estable por orden de categorías', () => {
  expect(allocate([0.333,0.334,0.333,0,0])).toEqual([33,34,33,0,0])
  expect(allocate([0.125,0.125,0.25,0.25,0.25])).toEqual([13,12,25,25,25])
})

for (const demo of demos) {
  test(demo.id + ' reproduce el resultado esperado y reparte exactamente 100 iconos', () => {
    const visits = predictAllVisits(model, demo)
    const last = visits.at(-1)!
    const target = demo.resultado_esperado_ultima_visita
    if (typeof target === 'string') {
      expect(target).toBe('no_aplica')
      expect(last.aplica).toBe(false)
      return
    }
    if (!last.aplica) throw new Error('Falta predicción')
    const p = last.p_respiracion_antes_o_a_la_vez[finalMonth - 1]
    expect(Math.abs(p - target.p_respiracion_antes_o_a_la_vez_12m)).toBeLessThan(1e-9)
    for (const [cause, expected] of Object.entries(target.cif_12m)) {
      const i = model.categorias.findIndex(c => c === cause) - 1
      expect(Math.abs(last.cif[finalMonth - 1][i] - expected)).toBeLessThan(1e-9)
    }
    for (const v of visits) {
      if (!v.aplica) continue
      for (const m of familyMonths) {
        const icons = allocate(probabilities(v, m))
        expect(icons.reduce((a,b) => a+b, 0)).toBe(100)
        expect(icons.every(n => Number.isInteger(n) && n >= 0)).toBe(true)
      }
    }
  })
}

import { expect, test } from 'vitest'
import {
  checkApplicability, contributions, dataQuality, deriveFeatures, predict, predictAllVisits,
} from '@/engine'
import { cases, model } from './fixtures'

function patient(id: string) {
  const found = cases.find(p => p.id === id)
  if (!found) throw new Error('Falta el caso ' + id)
  return found.entrada
}

test('probabilidades válidas, masa total y monotonía en todos los meses', () => {
  for (const { entrada } of cases) {
    for (const v of predictAllVisits(model, entrada)) {
      if (!v.aplica) continue
      expect(v.S).toHaveLength(model.parametros.tiempo.horizonte_max_meses)
      v.S.forEach((s, i) => {
        const p = v.p_por_mes[i]
        const cif = v.cif[i]
        expect([...p, ...cif, s].every(x => x >= 0 && x <= 1)).toBe(true)
        expect(Math.abs(p.reduce((a, b) => a + b, 0) - 1)).toBeLessThanOrEqual(1e-12)
        expect(Math.abs(cif.reduce((a, b) => a + b, s) - 1)).toBeLessThanOrEqual(1e-12)
        expect(s).toBeLessThanOrEqual(v.S[i - 1] ?? 1)
        expect(cif.every((x, k) => x >= (v.cif[i - 1]?.[k] ?? 0))).toBe(true)
      })
    }
  }
})

test('aplicabilidad absorbente, sin predicciones ni imputaciones después del evento', () => {
  for (const { entrada, visitas } of cases) {
    const results = predictAllVisits(model, entrada)
    const reports = dataQuality(model, entrada)
    let blocked = false
    results.forEach((v, i) => {
      blocked ||= v.visita_agregada.evt_gastro || v.visita_agregada.evt_vni
      expect(v.aplica).toBe(!blocked)
      expect(v.aplica).toBe(visitas[i].aplica)
      expect(v.avisos.some(a => a.codigo === 'no_aplica')).toBe(blocked)
      expect(reports[i].avisos).toEqual(v.avisos)
      if (blocked) {
        expect(reports[i].imputadas).toEqual([])
        expect(v).not.toHaveProperty('diseno_por_mes')
        expect(v).not.toHaveProperty('cif')
        expect(v).not.toHaveProperty('p_por_mes')
      }
    })
  }
  for (const id of ['N04', 'D02']) {
    const { registros } = patient(id)
    expect(checkApplicability(model, registros.at(-1)!, registros.slice(0, -1)).aplica).toBe(false)
  }
})

test.each([
  ['W01', 'vc', true], ['W02', 'vc', true], ['W03', 'vc', false],
  ['W04', 'peso_pct_cambio', true], ['W05', 'peso_pct_cambio', true], ['W06', 'peso_pct_cambio', false],
  ['W07', 'pend_vc', false], ['W08', 'pend_vc', true], ['W09', 'pend_vc', true],
  ['W10', 'pend_bulbar', false], ['W11', 'pend_bulbar', true],
] as const)('ventanas de medición y pendientes %s', (id, field, present) => {
  const p = patient(id)
  const d = deriveFeatures(model, p, p.registros, id === 'W10' || id === 'W11' ? 1 :
    predictAllVisits(model, p).length - 1)
  expect(d[field] !== null).toBe(present)
})

test('la ventana de pendientes incluye el extremo exacto del JSON', () => {
  const p = patient('W08')
  const [first, second] = p.registros
  const days = model.parametros.pendientes.ventana_dias
  const at = (dia: number) => deriveFeatures(model, p, [first, { ...second, dia }], 1)
  expect(at(days).pend_bulbar).not.toBeNull()
  expect(at(days + days * Number.EPSILON).pend_bulbar).toBeNull()
})

test('predicción individual y contribuciones independientes del horizonte', () => {
  const p = patient('S02')
  const v = predict(model, p, p.registros, 0)
  expect(v).toEqual(predictAllVisits(model, p)[0])
  if (!v.aplica) throw new Error('Falta predicción')
  const max = model.parametros.tiempo.horizonte_max_meses
  expect(contributions(model, v, 'solo_vni', max)).toEqual(contributions(model, v, 'solo_vni', 1))
  expect(() => contributions(model, v, 'solo_vni', max + 1)).toThrow(RangeError)
})

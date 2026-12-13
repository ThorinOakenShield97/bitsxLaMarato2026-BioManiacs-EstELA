import { readFileSync, readdirSync } from 'node:fs'
import { expect, test } from 'vitest'
import { contributions, predict, predictAllVisits, type Offsets, type Patient } from '@/engine'
import manifest from '../../model/golden_recalibracion/index.json'
import { cases, model, checksum } from './fixtures'
import { Comparison } from './compare'

test('todos los pacientes y perfiles de recalibración, incluida la identidad exacta', () => {
  const stats = new Comparison()
  const dir = 'model/golden_recalibracion/'
  const files = readdirSync(dir).filter(f => f.endsWith('.json') && f !== 'index.json')
  expect(files).toHaveLength(manifest.n_pacientes)
  expect(manifest.modelo_sha256_bytes).toBe(checksum.split(' ')[0])
  let valid = 0
  for (const file of files) {
    const patient: { id: string; entrada: Patient; perfiles: {id:string; delta: Offsets; visitas: unknown[]}[] } =
      JSON.parse(readFileSync(dir + file,'utf8'))
    const input = patient.entrada
    expect(input).toEqual(cases.find(p => p.id === patient.id)?.entrada)
    const original = predictAllVisits(model,input)
    expect(patient.perfiles.map(p => p.id)).toEqual(manifest.perfiles.map(p => p.id))
    for (const profile of patient.perfiles) {
      const offsets = profile.delta
      expect(offsets).toEqual(manifest.perfiles.find(p => p.id === profile.id)?.delta)
      const results = predictAllVisits(model,input,input.registros,offsets)
      if (profile.id === 'delta_cero') expect(results).toStrictEqual(original)
      const actual = results.map((v,i) => {
        expect(predict(model,input,input.registros,i,offsets)).toStrictEqual(v)
        const { visita_agregada, ...fields } = v
        expect(visita_agregada).toEqual(original[i].visita_agregada)
        if (!v.aplica) return fields
        valid++
        const contribuciones = Object.fromEntries(model.categorias.flatMap(cause =>
          cause === model.categoria_referencia ? [] : [[cause, Object.fromEntries(
            contributions(model,v,cause,model.parametros.tiempo.horizonte_max_meses).map(c => [c.variable,c.valor]))]]))
        return { ...fields, contribuciones, offsets }
      })
      stats.check(actual,profile.visitas,patient.id + '.' + profile.id)
    }
  }
  expect(valid).toBe(manifest.n_visitas_que_aplican_por_perfil * manifest.perfiles.length)
  console.info('Recalibración', {valid, ...stats})
})

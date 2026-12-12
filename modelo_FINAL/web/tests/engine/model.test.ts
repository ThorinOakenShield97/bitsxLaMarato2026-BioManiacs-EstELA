import { expect, test } from 'vitest'
import { loadModel } from '@/engine'
import { model, raw } from './fixtures'

test('valida la exportación original y detecta cambios de contenido', async () => {
  expect(model.sha256).toBe(JSON.parse(raw).sha256)
  const altered = raw.replace(JSON.stringify(model.version), '"alterada"')
  await expect(loadModel(altered)).rejects.toThrow('SHA-256')
})

test('rechaza un modelo sin coeficientes antes de calcular el hash', async () => {
  await expect(loadModel(raw.replace('"coeficientes"', '"incompleto"'))).rejects.toThrow('coeficientes')
})

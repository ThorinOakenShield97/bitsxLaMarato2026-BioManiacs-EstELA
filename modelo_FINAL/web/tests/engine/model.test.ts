import { createHash } from 'node:crypto'
import { expect, test } from 'vitest'
import { loadModel } from '@/engine'
import { model, raw, checksum } from './fixtures'

test('verifica los bytes antes de parsear, incluso si solo cambia el espacio final', async () => {
  expect(model.sha256).toBe(JSON.parse(raw.toString()).sha256)
  await expect(loadModel(Buffer.concat([raw, Buffer.from('\n')]), checksum)).rejects.toThrow('SHA-256')
  await expect(loadModel(raw, model.sha256 + '  modelo_web.json\n')).rejects.toThrow('SHA-256')
})

test('rechaza un modelo sin coeficientes aunque tenga el hash correcto', async () => {
  const altered = Buffer.from(raw.toString().replace('"coeficientes"', '"incompleto"'))
  const hash = createHash('sha256').update(altered).digest('hex')
  await expect(loadModel(altered, hash + '  modelo_web.json\n')).rejects.toThrow('coeficientes')
})

test('la copia incluida por Vite coincide con los bytes de la exportación', async () => {
  const { loadBundledModel } = await import('@/content/model')
  expect(await loadBundledModel()).toEqual(model)
})

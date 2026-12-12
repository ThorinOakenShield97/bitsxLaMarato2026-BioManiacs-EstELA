import { expect, test } from 'vitest'
import { formatRejection, validateProfile } from '@/domain/center'
import sample from '../../model/perfiles_centro/ejemplo_sintetico.json'
import { casos } from '../../model/perfiles_centro/ejemplos_rechazo.json'

test('perfil sintético y errores de esquema', () => {
  expect(validateProfile(sample).ok).toBe(true)
  for (const input of [null, {}, {...sample,fecha:'invalid'}, {...sample,delta:{}}]) {
    const result = validateProfile(input)
    if (result.ok) throw Error('Se aceptó un perfil inválido')
    expect(result.reasons[0].codigo).toBe('formato')
  }
})
for (const c of casos) test(c.caso, () => {
  const result = validateProfile(c.perfil)
  if (result.ok) throw Error('Se aceptó un perfil inválido')
  const reason = result.reasons.find(r => r.codigo === c.codigo_motivo)!
  expect(reason.valores).toEqual(c.valores)
  expect(formatRejection(reason,'es')).toBe(c.texto_referencia_es)
  expect(formatRejection(reason,'ca')).toBe(c.texto_referencia_ca)
})

import { readFileSync, readdirSync } from 'node:fs'
import { loadModel, type Patient, type DerivedFeatures } from '@/engine'

export const raw = readFileSync('model/modelo_web.json')
export const checksum = readFileSync('model/modelo_web.json.sha256', 'ascii')
export const model = await loadModel(raw, checksum)

interface Golden {
  id: string
  descripcion: string
  sintetico: boolean
  entrada: Patient
  visitas: Array<{
    aplica: boolean
    variables_derivadas: DerivedFeatures
    indice_visita: number
    dia: number
    visita_agregada: unknown
    avisos: unknown
  }>
  delta_eta_visita0_a_1?: unknown
}

function readGolden(name: string) {
  return JSON.parse(readFileSync('model/golden/' + name, 'utf8'))
}

export const manifest: {
  n_pacientes: number
  n_visitas: number
  n_visitas_que_aplican: number
  pacientes: { id: string; n_visitas: number }[]
} = readGolden('index.json')

export const cases: Golden[] = readdirSync('model/golden').sort()
  .filter(name => name.endsWith('.json') && name !== 'index.json')
  .map(readGolden)

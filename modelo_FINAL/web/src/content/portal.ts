import demo from '../../model/demo/pacientes_demo.json'
import utility from '../../model/resultados/utilidad.json'
import { salidas } from '../../model/modelo_web.json'
import type { Patient } from '@/engine'
export { default as scale } from '../../model/textos/alsfrs_r_es.json'
export { avisos } from '../../model/textos/avisos_es.json'
export { limitaciones } from '../../model/textos/limitaciones_es.json'

export type Demo = Patient & typeof demo.pacientes[number]
export const demos = demo.orden_sugerido.map(id => {
  const entry = demo.pacientes.find(p => p.id === id)
  if (!entry?.inventado) throw new Error('Demo no válida')
  return entry as Demo
})
export const months = salidas.cif_horizontes_mostrados
export const finalMonth = months[months.length - 1]
export const familyMonths = months.slice(-2)
const curve = utility.decisiones.find(d => d.id === 'a' + finalMonth)?.curva ?? []
export const benefit = curve.filter(row =>
  row.modelo - Math.max(0, row.todos, row.regla) > utility.margen_nb).map(row => row.pt)

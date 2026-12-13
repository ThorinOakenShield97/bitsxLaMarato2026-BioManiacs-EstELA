import demo from '../../model/demo/pacientes_demo.json'
import { text } from '@/i18n/localized'
import type { Patient } from '@/engine'

export const portalName = 'EstELA'

type DemoSource = typeof demo.pacientes[number]
export type Demo = Patient & Pick<DemoSource, 'id' | 'alias' | 'descripcion' | 'inventado' | 'guion'>
export const demos: Demo[] = demo.orden_sugerido.map(id => {
  const entry = demo.pacientes.find(person => person.id === id)
  if (!entry?.inventado) throw new Error('Caso de demostración no válido')
  return {
    ...entry,
    registros: entry.registros.map((visit) => ({
      dia: visit.dia, bulbar: visit.bulbar, respiratoria: visit.respiratoria, motora: visit.motora,
      q3: visit.q3, q5b: visit.q5b, q12: visit.q12, gastrostomia: visit.gastrostomia,
      vni: visit.ventilacion, vc: visit.fvc ?? visit.svc,
      vc_tipo: visit.fvc != null ? 'FVC' as const : visit.svc != null ? 'SVC' as const : null,
      peso: visit.peso, peso_unidad: visit.peso_unidad, autoinforme: visit.autoinforme,
    })),
  } as Demo
})
export const months = [3, 6, 12]
export const finalMonth = 12
export const familyMonths = months.slice(-2)

export function demoPatient(entry: Demo): Patient {
  return {
    edad: entry.edad,
    meses_inicio_primera: entry.meses_inicio_primera,
    registros: entry.registros,
  }
}

export function visitDisplayNames(patient: Patient, demoEntry?: Demo) {
  return patient.registros.map((visit, index) => demoEntry
    ? text.general.visitDay.replace('{{visit}}', String(index + 1)).replace('{{day}}', String(Math.round(visit.dia)))
    : String(index + 1))
}

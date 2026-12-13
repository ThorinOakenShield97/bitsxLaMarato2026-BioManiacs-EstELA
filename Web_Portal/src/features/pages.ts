import {
  House, ClipboardList, ClipboardPenLine, ListChecks, ChartSpline, Users, History, CircleHelp,
  Microscope, Printer, Presentation, ArrowLeftRight, GitCompare, type LucideIcon,
} from 'lucide-react'
import type es from '@/i18n/es.json'

export const pages = {
  inicio: House,
  ayuda: CircleHelp,
  formulario: ClipboardList,
  calidad: ListChecks,
  prediccion: ChartSpline,
  familia: Users,
  evolucion: History,
  cambios: ArrowLeftRight,
  comparacion: GitCompare,
  cuestionario: ClipboardPenLine,
  cientifico: Microscope,
  informe: Printer,
  demo: Presentation,
} satisfies Partial<Record<keyof typeof es.pages, LucideIcon>>

export type Page = keyof typeof pages

export function currentPage(): Page {
  const key = window.location.hash.slice(1)
  return Object.hasOwn(pages, key) ? key as Page : 'inicio'
}

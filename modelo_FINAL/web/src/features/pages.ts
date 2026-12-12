import {
  House, ClipboardList, ListChecks, ChartSpline, Users, History,
  ArrowRightLeft, Presentation,
  type LucideIcon,
} from 'lucide-react'
import type es from '@/i18n/es.json'

export const pages = {
  inicio: House,
  formulario: ClipboardList,
  calidad: ListChecks,
  prediccion: ChartSpline,
  familia: Users,
  evolucion: History,
  cambios: ArrowRightLeft,
  demo: Presentation,
} satisfies Partial<Record<keyof typeof es.pages, LucideIcon>>

export type Page = keyof typeof pages

export function currentPage(): Page {
  const key = window.location.hash.slice(1)
  return Object.hasOwn(pages, key) ? key as Page : 'inicio'
}

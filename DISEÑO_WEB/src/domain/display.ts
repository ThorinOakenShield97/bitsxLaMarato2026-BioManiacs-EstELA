import { language } from '@/i18n'
import type { Prediction } from '@/engine'
export type Valid = Extract<Prediction, { aplica: true }>
export const defaults = { low: 20, high: 30 }
export const familyAction = (probability: number) => probability >= defaults.high / 100
const locales = { es: 'es-ES', ca: 'ca-ES', en: 'en-GB' }
const locale = () => locales[language()]

export function visitDate(iso: string) {
  if (language() !== 'en') return iso.split('-').reverse().join('/')
  return new Date(iso + 'T00:00:00Z').toLocaleDateString(locale(), {
    day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
  })
}

export const percent = (x: number) => x.toLocaleString(locale(), { style: 'percent', maximumFractionDigits: 1 })
export const measuredPercent = (x: number) => (x / 100).toLocaleString(locale(), { style: 'percent', maximumFractionDigits: 3 })
export const number = (x: number) => x.toLocaleString(locale(), { maximumFractionDigits: 3 })
export const probabilities = (v: Valid, month: number) => [v.S[month - 1], ...v.cif[month - 1]]
export const frequency = (p: number) => Math.round(p * 100)

/** Método del mayor resto. Los empates conservan el orden del modelo. */
export function allocate(probabilities: number[]) {
  const quotas = probabilities.map(p => p * 100)
  const counts = quotas.map(Math.floor)
  const remaining = 100 - counts.reduce((a, b) => a + b, 0)
  const ranked = quotas.map((q, i) => ({ i, remainder: q - counts[i] }))
    .sort((a, b) => b.remainder - a.remainder)
  for (const { i } of ranked.slice(0, remaining)) counts[i]++
  return counts
}

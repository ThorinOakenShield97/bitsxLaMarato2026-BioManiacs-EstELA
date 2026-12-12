import { useMemo, useState } from 'react'
import { dataQuality, predictAllVisits, type Model } from '@/engine'
import { asPatient, type FormData, type History } from '@/domain/clinical'
import { defaults } from '@/domain/display'
import type { Demo } from '@/content/portal'
import { text } from '@/i18n/localized'

export function useSession(model: Model) {
  const [history, setHistory] = useState<History>({ id: '', entries: [] })
  const rows = history.entries
  const [demo, setDemo] = useState<Demo>()
  const [index, select] = useState(0)
  const [research, setResearch] = useState(false)
  const [thresholds, configure] = useState(defaults)
  const patient = useMemo(() => demo ?? (rows.length ? asPatient(model, rows) : null), [demo, model, rows])
  const predictions = useMemo(() => patient ? predictAllVisits(model, patient) : [], [model, patient])
  const quality = useMemo(() => patient ? dataQuality(model, patient) : [], [model, patient])
  const names = predictions.map((v, i) => demo ? text.general.day + ' ' + v.dia :
    rows[i].date.split('-').reverse().join('/'))
  const update = (entries: FormData[], i: number) => {
    const id = entries.length ? history.id || crypto.randomUUID() : ''
    setHistory({ id, entries })
    select(Math.max(0, Math.min(i, entries.length - 1)))
  }
  const choose = (entry?: Demo) => {
    setDemo(entry)
    select(Math.max(0, (entry?.registros.length ?? rows.length) - 1))
    configure(defaults)
  }
  return { research, setResearch, patient, rows, update, demo, choose, predictions, quality, index, select, names, model,
    current: predictions[index], thresholds, configure }
}
export type Session = ReturnType<typeof useSession>

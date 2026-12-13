import { useMemo, useState } from 'react'
import type { CenterProfile } from '@/engine/center'
import { dataQuality, predictAllVisits, type Model } from '@/engine'
import { asPatient, type FormData, type History } from '@/domain/clinical'
import { visitDate } from '@/domain/display'
import type { Demo } from '@/content/portal'
import { text } from '@/i18n/localized'

export function useSession(base: Model, initialDemo?: Demo) {
  const [center,setCenter] = useState<CenterProfile>()
  const model = useMemo(()=>center ? {...base,center} : base,[base,center])
  const [history, setHistory] = useState<History>({ id: '', entries: [] })
  const rows = history.entries
  const [demo, setDemo] = useState<Demo | undefined>(initialDemo)
  const [index, select] = useState((initialDemo?.registros.length ?? 1) - 1)
  const patient = useMemo(() => demo ?? (rows.length ? asPatient(rows) : null), [demo, rows])
  const predictions = useMemo(() => patient ? predictAllVisits(model, patient) : [], [model, patient])
  const quality = useMemo(() => patient ? dataQuality(model, patient) : [], [model, patient])
  const names = predictions.map((v, i) => demo ? text.general.visitDay
    .replace('{{visit}}', String(i + 1)).replace('{{day}}', String(Math.round(v.dia)))
    : rows[i]?.date ? visitDate(rows[i].date) : String(i + 1))
  const update = (entries: FormData[], i: number) => {
    const id = entries.length ? history.id || crypto.randomUUID() : ''
    setHistory({ id, entries })
    if (center?.sintetico) setCenter(undefined)
    setDemo(undefined)
    select(Math.max(0, Math.min(i, entries.length - 1)))
  }
  const choose = (entry?: Demo) => {
    if (!entry && center?.sintetico) setCenter(undefined)
    setDemo(entry)
    select(Math.max(0, (entry?.registros.length ?? rows.length) - 1))
  }
  return { setCenter, patient, rows, update, demo, choose, predictions, quality, index,
    select, names, model, current: predictions[index] }
}
export type Session = ReturnType<typeof useSession>

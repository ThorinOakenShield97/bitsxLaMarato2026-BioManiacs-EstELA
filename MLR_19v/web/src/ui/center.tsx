import { useRef, useState } from 'react'
import { X } from 'lucide-react'
import example from '../../model/perfiles_centro/ejemplo_sintetico.json'
import { validateProfile, formatRejection, type Rejection } from '@/domain/center'
import { months } from '@/content/portal'
import type { Session } from '@/state/session'
import { text } from '@/i18n/localized'
import i18n from '@/i18n'
import { probabilities, percent } from '@/domain/display'
import { Button } from './button'
import { Grid } from './grid'

export function centerLabel({center}: Session) {
  if (!center) return text.center.original
  const name = center.etiqueta === example.etiqueta ? text.center.synthetic : center.nombre
  return text.center.active + ' ' + name + ' · ' + center.fecha
}

export function CenterPicker({ s, triggerLabel }: {s: Session; triggerLabel?: string}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [errors,setErrors] = useState<Rejection[]>([])
  const [busy,setBusy] = useState(false)
  const t = text.center
  function apply(input: unknown) {
    const result = validateProfile(input)
    if (!result.ok) return setErrors(result.reasons)
    s.setCenter(result.profile)
    dialog.current?.close()
  }
  return <>
    <Button className="profile-button" variant="ghost" aria-haspopup="dialog" aria-description={t.title} title={text.access.model}
      onClick={() => {setErrors([]); dialog.current?.showModal()}}>
      <span>{triggerLabel ?? centerLabel(s)}</span>
    </Button>
    <dialog ref={dialog} aria-labelledby="center-title" className="center-dialog" onCancel={e => { if (busy) e.preventDefault() }}>
      <div className="stack">
        <div className="between">
          <h2 id="center-title">{t.title}</h2>
          <Button variant="ghost" disabled={busy} aria-label={text.form.cancel} onClick={() => dialog.current?.close()}><X aria-hidden/></Button>
        </div>
        <p>{centerLabel(s)}</p>
        {s.center && <Button disabled={busy} onClick={() => {s.setCenter(undefined); dialog.current?.close()}}>{t.restore}</Button>}
        <p>{t.local}</p>
        <label className="field">{t.load}<input type="file" accept=".json,application/json" disabled={busy} onChange={async e => {
          const file = e.target.files?.[0]
          e.target.value = ''
          if (!file) return
          setBusy(true)
          try { apply(JSON.parse(await file.text())) }
          catch { setErrors([{codigo:'formato',valores:{detalle:'JSON'}}]) }
          finally { setBusy(false) }
        }}/></label>
        {s.demo && <><p>{t.synthetic}</p><Button disabled={busy} onClick={() => apply(example)}>{t.example}</Button></>}
        <div role="alert">{errors.map((error,i) => <p className="error" key={i}>
          {formatRejection(error,i18n.language === 'ca' ? 'ca' : 'es')}</p>)}</div>
      </div>
    </dialog>
  </>
}

export function CenterComparison({s}: {s: Session}) {
  const base = s.original[s.index]
  const current = s.current
  if (!s.center || !base.aplica || !current.aplica) return null
  return <section className="card">
    <h2>{text.center.compare}</h2>
    <p>{centerLabel(s)}</p>
    <Grid headers={[text.general.month,text.pro.cause,text.center.original,text.center.profile]}
      rows={months.flatMap(m => [...s.model.categorias,'resp' as const].map((c,i) =>
        [m,text.events[c],...[base,current].map(v => percent(c === 'resp'
          ? v.p_respiracion_antes_o_a_la_vez[m-1] : probabilities(v,m)[i]))]))}/>
  </section>
}

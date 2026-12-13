import { useRef, useState } from 'react'
import { Building2, ChevronDown, Download, Upload, X } from 'lucide-react'
import type { Session } from '@/state/session'
import { calculateCurves, predictAllVisits, type Model } from '@/engine'
import { CenterError, exampleCohort, readCenter, trainCenter, type CenterProfile, type TrainingData } from '@/engine/center'
import { demos } from '@/content/portal'
import { percent, number } from '@/domain/display'
import { text } from '@/i18n/localized'
import { Button } from './button'
import { Grid } from './grid'

function saveJSON(value: unknown, name: string) {
  const link = document.createElement('a')
  link.download = name+'.json'
  link.href = URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}))
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),3000)
}

export function ProfileNote({model}: {model: Model}) {
  const p = model.center
  if (!p) return null
  return <aside className="notice profile-note">
    <strong>{p.sintetico ? text.center.synthetic : text.training.active} · {p.pacientes} {text.general.people}</strong>
    <p>{text.training.warning}</p>
    <small>δ · {p.delta.map((v,i)=>text.events[model.categorias[i+1]]+' '+number(v)).join(' / ')}</small>
  </aside>
}

function Preview({s,profile}: {s:Session;profile:CenterProfile}) {
  const t = text.training
  const base = {...s.model,center:undefined}
  const useDemo = !s.current?.aplica || (profile.sintetico && !s.demo)
  const v = useDemo ? predictAllVisits(base,demos[0]).at(-1)! : s.current!
  const original = calculateCurves(base,v.variables_derivadas)
  const adjusted = calculateCurves({...base,center:profile},v.variables_derivadas)
  return <>
    <h3>{text.center.compare} · 6 {text.general.months}</h3>
    <p>{useDemo ? text.general.synthetic+' · '+demos[0].alias : (s.demo ? s.demo.alias+' · ' : '')+s.names[s.index]}</p>
    <Grid headers={[text.pro.cause,'PRO-ACT',text.center.profile]}
      rows={s.model.categorias.map((k,i)=>[text.events[k],...[original,adjusted].map(c=>percent(i ? c.cif[5][i-1] : c.S[5]))])}/>
    <p className="muted">{t.warning}</p>
  </>
}

export function TrainingPicker({s}: {s:Session}) {
  const t = text.training
  const active = s.model.center
  const menu = useRef<HTMLDetailsElement>(null)
  const dialog = useRef<HTMLDialogElement>(null)
  const job = useRef<AbortController | null>(null)
  const [busy,setBusy] = useState(false)
  const [data,setData] = useState<TrainingData>()
  const [profile,setProfile] = useState<CenterProfile>()
  const [error,setError] = useState<CenterError>()
  const counts = data?.counts ?? profile?.eventos
  function clear() {
    job.current?.abort()
    setBusy(false)
    setData(undefined)
    setProfile(undefined)
    setError(undefined)
  }
  async function run(file?: File, training?: TrainingData) {
    clear()
    const controller = new AbortController()
    job.current = controller
    setBusy(true)
    try {
      if (file && file.size > 5*1024*1024) throw new CenterError('file')
      const result = training ? await trainCenter(s.model,training,controller.signal) :
        readCenter(file ? JSON.parse(await file.text()) : exampleCohort(),s.model)
      if (controller.signal.aborted) return
      if ('records' in result) setData(result)
      else setProfile(result)
    } catch (e) {
      if (!controller.signal.aborted) setError(e instanceof CenterError ? e : new CenterError('invalid'))
    } finally {
      if (!controller.signal.aborted) setBusy(false)
    }
  }
  function apply(next?: CenterProfile) {
    if (next?.sintetico && !s.demo) {
      const draft = document.querySelector<HTMLFormElement>('.clinical-editor')
      if (draft?.dataset.dirty
        && !window.confirm(t.draft)) return
      s.choose(demos[0])
      window.location.hash = 'prediccion'
    }
    s.setCenter(next)
    dialog.current?.close()
    menu.current!.open = false
  }
  return <>
    <details className="model-picker" ref={menu}>
      <summary className="model-picker-trigger">
        <Building2 size={16} aria-hidden/>
        <span className="model-picker-copy"><small>{text.general.activeModel}</small>
          <strong>{active ? active.sintetico ? t.demo : t.active : 'PRO-ACT'}</strong></span>
        <ChevronDown size={15} aria-hidden/>
      </summary>
      <div className="model-picker-menu">
        <p className="model-picker-current">PRO-ACT · <strong>{s.model.nombre}</strong></p>
        <Button aria-haspopup="dialog" onClick={()=>{menu.current!.open=false; dialog.current?.showModal()}}>
          <Upload size={16} aria-hidden/>{t.open}
        </Button>
        {active && <>
          <Button variant="ghost" onClick={()=>saveJSON(active,'perfil-ela-m3')}>{t.save}</Button>
          <Button variant="ghost" onClick={()=>apply()}>{text.center.restore}</Button>
        </>}
      </div>
    </details>
    <dialog ref={dialog} className="training-dialog" aria-labelledby="training-title" onClose={clear}>
      <div className="stack">
        <div className="between">
          <h2 id="training-title">{t.title}</h2>
          <Button variant="ghost" aria-label={text.form.cancel} onClick={()=>dialog.current?.close()}><X size={19}/></Button>
        </div>
        <p>{t.intro}</p>
        <p className="notice">{text.center.local} {t.privacy}</p>
        <details><summary>{t.format}</summary>
          <p>{t.contract}</p>
          <ul>{s.model.metadata.variables.map(v=><li key={v.id}><code>{v.id}</code> · {text.labels[v.id]} ({v.min}–{v.max})</li>)}</ul>
          <p>{t.outcome}</p><code>{s.model.categorias.join(' · ')}</code>
          <p>{t.rules}</p>
        </details>
        <div className="row">
          <Button variant="ghost" onClick={()=>saveJSON(exampleCohort(),'ejemplo-ela-m3')}><Download size={16}/>{t.template}</Button>
          <Button variant="ghost" disabled={busy} onClick={()=>run()}>{t.example}</Button>
        </div>
        <label className="field">{t.input}
          <input type="file" accept=".json,application/json" disabled={busy} onChange={e=>{
            const file = e.target.files?.[0]
            e.target.value=''
            if (file) void run(file)
          }}/>
        </label>
        {busy && <p role="status">{t.busy}</p>}
        {error && <p className="error" role="alert">{t[error.code]} {error.detail}</p>}
        {counts && <div role="status">
          <strong>{(data?.synthetic ?? profile?.sintetico) ? text.center.synthetic : text.center.title} · {data?.records.length ?? profile?.pacientes} {text.general.people}</strong>
          {data && data.excluded>0 && <p>{t.excluded} · {data.excluded}</p>}
          <Grid headers={[t.eventsTitle, text.general.people,profile?'δ':t.fit]}
            rows={counts.map((n,i)=>[text.pro.causes[i],n,profile ? number(profile.delta[i]) : n>=20 ? text.report.yes : text.report.no])}/>
        </div>}
        {data && <Button onClick={()=>run(undefined,data)}>{t.train}</Button>}
        {profile && <>
          <Preview s={s} profile={profile}/>
          {profile.sintetico && <p>{t.syntheticOnly}</p>}
          <div className="row">
            <Button onClick={()=>apply(profile)}>{t.apply}</Button>
            <Button variant="ghost" onClick={()=>saveJSON(profile,'perfil-ela-m3')}>{t.save}</Button>
          </div>
        </>}
      </div>
    </dialog>
  </>
}

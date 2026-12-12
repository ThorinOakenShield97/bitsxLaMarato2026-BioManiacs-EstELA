import { useState } from 'react'
import { useForm, useWatch, type FieldPath } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { initial, validation, type FormData } from '@/domain/clinical'
import { scale } from '@/content/portal'
import type { Session } from '@/state/session'
import es from '@/i18n/es.json'
import { Button } from './button'
import { Derived, Link } from './common'

const f = es.form
function Editor({ s, rows, index, close }: {
  s: Session; rows: FormData[]; index: number; close: () => void
}) {
  const { model } = s
  const { register, handleSubmit, control, getFieldState, formState } = useForm<FormData>({
    defaultValues: initial(rows, index), resolver: zodResolver(validation(model, rows, index)),
  })
  const mode = useWatch({ control, name: 'mode' })
  const field = (key: FieldPath<FormData>, title: string, options?: string[][], type = 'number') => {
    const error = getFieldState(key, formState).error
    const props = { ...register(key), 'aria-invalid': !!error, 'aria-describedby': error ? key + '-error' : undefined }
    return <label className="field" key={key}>{title}
      {options ? <select {...props}><option value="">{f.select}</option>
        {options.map(([value, name]) => <option key={value} value={value}>{name}</option>)}</select>
        : <input {...props} type={type} step={type === 'number' ? 'any' : undefined}/>}
      {error && <span className="error" id={key + '-error'}>{String(error.message)}</span>}
    </label>
  }
  function save(data: FormData) {
    const next = [...rows]
    next[index] = data
    s.update(next, index)
    close()
  }
  return <form className="stack" autoComplete="off" noValidate onSubmit={handleSubmit(save)}>
    <section className="card">
      <h2>{rows[index] ? f.editing : f.new}</h2>
      {field('date', f.date, undefined, 'date')}
      {index === 0 && <fieldset><legend>{f.first}</legend><div className="fields">
        {field('age', f.age)}
        {field('sex', f.sex, [['mujer', f.mujer], ['hombre',f.hombre]])}
        {field('onset', f.onset, [['bulbar', f.bulbar],['no_bulbar',f.no_bulbar],['desconocido', f.desconocido]])}
        {field('start', f.start, undefined, 'date')}
      </div></fieldset>}
    </section>
    <fieldset className="card">
      <legend>{f.mode}</legend>
      <div className="row">{(['items','scores'] as const).map(key =>
        <label className="tick" key={key}><input type="radio" value={key} {...register('mode')}/>{f[key]}</label>)}</div>
      {mode === 'items' ? <>
        <p className="muted">{scale.aviso}</p>
        <div className="columns">{scale.items.map(item => field('items.' + item.codigo as FieldPath<FormData>,
          item.titulo, item.opciones.map(o => [String(o.valor), o.valor + ' · ' + o.texto])))}</div>
      </> : <div className="fields">{field('bulbar', f.bulbar)}{field('respiratoria', f.respiratoria)}{field('total', f.total)}</div>}
    </fieldset>
    <section className="card">
      <h2>{f.measure}</h2><p className="muted">{f.optional}</p>
      <div className="columns">
        {field('vc', f.vc)}{field('type', f.type, model.parametros.capacidad_vital.preferencia_tipo.map(t => [t,t]))}
        {field('weight', f.weight)}{field('unit', f.unit, Object.keys(model.parametros.peso.factor_a_kg).map(u => [u,u]))}
      </div>
      <fieldset><legend>{f.events}</legend>
        {(['gastrostomia','vni','autoinforme'] as const).map(key =>
          <label key={key} className="tick"><input type="checkbox" {...register(key)}/>{f[key]}</label>)}
      </fieldset>
    </section>
    {Object.keys(formState.errors).length > 0 && <p className="error" role="alert">{f.invalid}</p>}
    <div className="row"><Button type="submit">{f.save}</Button>
      {!!rows.length && <Button type="button" variant="ghost" onClick={close}>{f.cancel}</Button>}
    </div>
  </form>
}

export function Clinical({ s }: { s: Session }) {
  const [edit, setEdit] = useState<number | null>(null)
  const [pending, setPending] = useState<FormData[]>()
  function begin(i: number) {
    setEdit(i)
    document.querySelector('main')?.scrollTo?.(0,0)
  }
  if (s.demo) return <div className="card"><p>{f.demo}</p><Button onClick={() => s.choose()}>{f.back}</Button></div>
  if (!s.rows.length || edit != null) return <Editor s={s} rows={pending ?? s.rows} index={edit ?? 0} close={() => {
    setPending(undefined)
    setEdit(null)
    document.querySelector('main')?.scrollTo?.(0,0)
  }}/>
  function remove(i: number) {
    if (!confirm(f.remove)) return
    const rows = s.rows.filter((_, n) => n !== i)
    if (!i && rows.length) {
      const { sex, onset, start } = s.rows[0]
      rows[0] = { ...rows[0], age: '', sex, onset, start }
      setPending(rows)
      begin(0)
      return
    }
    s.update(rows, i)
  }
  return <>
    <section className="card">
      <div className="between"><h2>{f.history}</h2>
        <Button onClick={() => begin(s.rows.length)}>{f.add}</Button></div>
      {s.names.map((name, i) => <div className="between" key={name}>
        <Button variant={s.index === i ? 'default' : 'ghost'} onClick={() => s.select(i)}>{name}</Button>
        <div className="row"><Button variant="ghost" onClick={() => begin(i)}>{f.edit}</Button>
          <Button variant="ghost" onClick={() => remove(i)}>{f.delete}</Button></div>
      </div>)}
      <Button variant="ghost" onClick={() => { if (confirm(f.confirm)) s.update([],0) }}>{f.clear}</Button>
    </section>
    <Derived v={s.current}/>
    <div className="row"><Link page="calidad"/><Link page="prediccion"/></div>
  </>
}

import { useEffect, useState } from 'react'
import { useForm, useWatch, type FieldPath } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { initial, validation, type FormData } from '@/domain/clinical'

import type { Session } from '@/state/session'
import { text, scale } from '@/i18n/localized'
import { Button } from './button'
import { Derived, Link } from './common'

function Editor({ s, rows, index, close }: {
  s: Session; rows: FormData[]; index: number; close: () => void
}) {
  const { model } = s
  const { register, handleSubmit, control, trigger, getFieldState, formState } = useForm<FormData>({
    defaultValues: initial(rows, index), resolver: zodResolver(validation(model, rows, index)),
  })
  const mode = useWatch({ control, name: 'mode' })
  const messages = text.errors
  const submitted = formState.isSubmitted
  useEffect(() => {
    if (submitted) void trigger()
  }, [messages, submitted, trigger])
  const field = (key: FieldPath<FormData>, title: string, options?: string[][], type = 'number') => {
    const error = getFieldState(key, formState).error
    const props = { ...register(key), 'aria-invalid': !!error, 'aria-describedby': error ? key + '-error' : undefined }
    return <label className="field" key={key}>{title}
      {options ? <select {...props}><option value="">{text.form.select}</option>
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
      <h2>{rows[index] ? text.form.editing : text.form.new}</h2>
      {field('date', text.form.date, undefined, 'date')}
      {index === 0 && <fieldset><legend>{text.form.first}</legend><div className="fields">
        {field('age', text.form.age)}
        {field('sex', text.form.sex, [['mujer', text.form.mujer], ['hombre',text.form.hombre]])}
        {field('onset', text.form.onset, [['bulbar', text.form.bulbar],['no_bulbar',text.form.no_bulbar],['desconocido', text.form.desconocido]])}
        {field('start', text.form.start, undefined, 'date')}
      </div></fieldset>}
    </section>
    <fieldset className="card">
      <legend>{text.form.mode}</legend>
      <div className="row">{(['items','scores'] as const).map(key =>
        <label className="tick" key={key}><input type="radio" value={key} {...register('mode')}/>{text.form[key]}</label>)}</div>
      {mode === 'items' ? <>
        <p className="muted">{scale.aviso}</p>
        <div className="columns">{scale.items.map(item => field('items.' + item.codigo as FieldPath<FormData>,
          item.titulo, item.opciones.map(o => [String(o.valor), o.valor + ' · ' + o.texto])))}</div>
      </> : <div className="fields">{field('bulbar', text.form.bulbar)}{field('respiratoria', text.form.respiratoria)}{field('total', text.form.total)}</div>}
    </fieldset>
    <section className="card">
      <h2>{text.form.measure}</h2><p className="muted">{text.form.optional}</p>
      <div className="columns">
        {field('vc', text.form.vc)}{field('type', text.form.type, model.parametros.capacidad_vital.preferencia_tipo.map(t => [t,t]))}
        {field('weight', text.form.weight)}{field('unit', text.form.unit, Object.keys(model.parametros.peso.factor_a_kg).map(u => [u,u]))}
      </div>
      <fieldset><legend>{text.form.events}</legend>
        {(['gastrostomia','vni','autoinforme'] as const).map(key =>
          <label key={key} className="tick"><input type="checkbox" {...register(key)}/>{text.form[key]}</label>)}
      </fieldset>
    </section>
    {Object.keys(formState.errors).length > 0 && <p className="error" role="alert">{text.form.invalid}</p>}
    <div className="row"><Button type="submit">{text.form.save}</Button>
      {!!rows.length && <Button type="button" variant="ghost" onClick={close}>{text.form.cancel}</Button>}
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
  if (s.demo) return <div className="card"><p>{text.form.demo}</p><Button onClick={() => s.choose()}>{text.form.back}</Button></div>
  if (!s.rows.length || edit != null) return <Editor s={s} rows={pending ?? s.rows} index={edit ?? 0} close={() => {
    setPending(undefined)
    setEdit(null)
    document.querySelector('main')?.scrollTo?.(0,0)
  }}/>
  function remove(i: number) {
    if (!confirm(text.form.remove)) return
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
      <div className="between"><h2>{text.form.history}</h2>
        <Button onClick={() => begin(s.rows.length)}>{text.form.add}</Button></div>
      {s.names.map((name, i) => <div className="between" key={name}>
        <Button variant={s.index === i ? 'default' : 'ghost'} onClick={() => s.select(i)}>{name}</Button>
        <div className="row"><Button variant="ghost" onClick={() => begin(i)}>{text.form.edit}</Button>
          <Button variant="ghost" onClick={() => remove(i)}>{text.form.delete}</Button></div>
      </div>)}
      <Button variant="ghost" onClick={() => { if (confirm(text.form.confirm)) s.update([],0) }}>{text.form.clear}</Button>
    </section>
    <Derived v={s.current}/>
    <div className="row"><Link page="calidad"/><Link page="prediccion"/></div>
  </>
}

import { useState, type FormEvent } from 'react'
import { empty, validation, type FormData } from '@/domain/clinical'
import type { Session } from '@/state/session'
import { text } from '@/i18n/localized'
import { Button } from './button'

type TextField = Exclude<keyof FormData, 'vni' | 'autoinforme'>
type IssueMap = Record<string, string>

const profileFields = ['age', 'sex', 'onset', 'months_start'] as const

export function Clinical({ s }: { s: Session }) {
  const [rows, setRows] = useState<FormData[]>(() =>
    s.rows.length ? s.rows.map(row => ({ ...row })) : [{ ...empty }])
  const [issues, setIssues] = useState<IssueMap>({})
  const [formError, setFormError] = useState('')
  const { model } = s

  function updateField(index: number, name: keyof FormData, value: string | boolean) {
    setRows(previous => {
      const next = previous.map(row => ({ ...row }))
      next[index] = { ...next[index], [name]: value }
      if (index === 0 && profileFields.includes(name as typeof profileFields[number])) {
        for (let i = 1; i < next.length; i++) next[i] = { ...next[i], [name]: value }
      }
      return next
    })
    setFormError('')
  }

  function addVisit() {
    const first = rows[0]
    setRows([...rows, {
      ...empty, age: first.age, sex: first.sex, onset: first.onset, months_start: first.months_start,
    }])
  }

  function removeVisit(index: number) {
    if (rows.length <= 1) return
    if (!window.confirm(text.form.remove)) return
    const next = rows.filter((_, i) => i !== index)
    if (index === 0) {
      next[0] = { ...next[0], age: '', months_start: '' }
    }
    setRows(next)
    setIssues({})
  }

  function field(index: number, name: TextField, label: string, options?: string[][],
    type = 'number', note?: string, min?: number, max?: number, step?: string) {
    const issue = issues[`${index}.${name}`]
    const value = rows[index][name] as string
    const describedBy = issue ? `visit-${index}-${name}-error` : undefined
    return <label className="field" key={name}>{label}
      {options ? <select value={value} aria-invalid={Boolean(issue)} aria-describedby={describedBy}
        onChange={event => updateField(index, name, event.target.value)}>
        {options.map(([option, title]) => <option key={option} value={option}>{title}</option>)}
      </select> : <input type={type} value={value} min={min} max={max} step={step ?? (type === 'number' ? 'any' : undefined)}
        aria-invalid={Boolean(issue)} aria-describedby={describedBy}
        onChange={event => updateField(index, name, event.target.value)}/>}
      {note && <small className="field-note">{note}</small>}
      {issue && <small className="error" id={describedBy}>{issue}</small>}
    </label>
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const nextIssues: IssueMap = {}
    rows.forEach((row, index) => {
      const parsed = validation(model, rows, index).safeParse(row)
      if (!parsed.success) parsed.error.issues.forEach(issue => {
        const path = issue.path.join('.')
        if (path) nextIssues[`${index}.${path}`] = issue.message
      })
    })
    setIssues(nextIssues)
    if (Object.keys(nextIssues).length) {
      setFormError(text.form.invalid)
      document.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus()
      return
    }
    setFormError('')
    s.update(rows, rows.length - 1)
    window.location.hash = 'familia'
  }

  if (s.demo) return <div className="card"><p>{text.form.demo}</p>
    <Button onClick={() => s.choose()}>{text.form.back}</Button></div>

  const q3Hint = text.form.q3Criteria.replace('{{value}}', String(model.parametros.aplicabilidad.gastrostomia_q3_max))
  const r3Hint = text.form.r3Criteria.replace('{{value}}', String(model.parametros.aplicabilidad.vni_r3_max))
  const q3Options = [['no_consta', text.form.noConsta], ...[0, 1, 2, 3, 4].map(n => [String(n), String(n)])]
  const q5bOptions = [['no_consta', text.form.noConsta], ['no', text.form.no], ['si', text.form.si]]

  return <form className="stack clinical-editor" autoComplete="off" noValidate onSubmit={submit}>
    <fieldset className="card profile-card">
      <legend>{text.form.context}</legend>
      <div className="fields clinical-profile-grid">
        {field(0, 'age', text.form.age, undefined, 'number', undefined, 18, 100, '1')}
        {field(0, 'sex', text.form.sex, [['', text.form.select], ['mujer', text.form.mujer], ['hombre', text.form.hombre]])}
        {field(0, 'onset', text.form.onset, [['bulbar', text.form.bulbarOnset], ['no_bulbar', text.form.no_bulbar], ['desconocido', text.form.desconocido]])}
        {field(0, 'months_start', text.form.monthsStart, undefined, 'number', text.form.durationOptional, 0, 240, '0.1')}
      </div>
    </fieldset>

    <div className="section-heading visit-heading">
      <div><p className="eyebrow">{text.form.measure}</p><h2>{text.form.history}</h2></div>
      <Button type="button" variant="ghost" className="add-visit-button" onClick={addVisit}>
        <span aria-hidden="true">＋</span>{text.form.add}
      </Button>
    </div>
    <div className="form-guidance"><span aria-hidden="true">↳</span><p>{text.form.visitHint}</p></div>

    <div className="visit-list">
      {rows.map((row, index) => <section className="card clinical-visit-card" key={index}>
        <div className="visit-card-head"><h2>{text.general.visit} {index + 1}</h2>
          <Button type="button" variant="ghost" className="remove-visit-button"
            disabled={rows.length === 1} onClick={() => removeVisit(index)}>{text.form.removeVisit}</Button>
        </div>
        <div className="fields clinical-entry-grid">
          {field(index, 'date', text.form.date, undefined, 'date')}
          {field(index, 'total', text.form.total, undefined, 'number', undefined, 0, 48, '1')}
          {field(index, 'bulbar', text.form.bulbar, undefined, 'number', undefined, 0, 12, '1')}
          {field(index, 'respiratoria', text.form.respiratoria, undefined, 'number', undefined, 0, 12, '1')}
          {field(index, 'q3', text.form.q3, q3Options, 'number', q3Hint)}
          {field(index, 'q5b', text.form.q5b, q5bOptions)}
          {field(index, 'r3', text.form.r3, q3Options, 'number', r3Hint)}
          <fieldset className="visit-flags">
            <legend>{text.form.events}</legend>
            <label className="tick"><input type="checkbox" checked={row.vni}
              onChange={event => updateField(index, 'vni', event.target.checked)}/>{text.form.vni}</label>
            <label className="tick"><input type="checkbox" checked={row.autoinforme}
              onChange={event => updateField(index, 'autoinforme', event.target.checked)}/>{text.form.autoinforme}</label>
          </fieldset>
        </div>
        <details className="optional-measures">
          <summary>{text.form.optionalTitle}</summary>
          <p>{text.form.optional}</p>
          <div className="fields optional-measure-grid">
            {field(index, 'vc', text.form.vc, undefined, 'number', text.form.vcHint, 10, 200, 'any')}
            {field(index, 'type', text.form.type, [['FVC', 'FVC'], ['SVC', 'SVC']])}
            {field(index, 'weight', text.form.weight, undefined, 'number', undefined, 1, 300, 'any')}
            {field(index, 'unit', text.form.unit, Object.keys(model.parametros.peso.factor_a_kg).map(unit => [unit, unit]))}
          </div>
        </details>
      </section>)}
    </div>

    {formError && <p className="form-error" role="alert">{formError}</p>}
    <div className="form-footer">
      <p className="privacy-foot"><span aria-hidden="true">◉</span><span>{text.general.privacy}</span></p>
      <Button type="submit" className="calculate-button">{text.form.calculate}<span aria-hidden="true">→</span></Button>
    </div>
  </form>
}

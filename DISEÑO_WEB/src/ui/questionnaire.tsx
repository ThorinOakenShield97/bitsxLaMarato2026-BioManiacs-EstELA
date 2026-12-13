import { useState } from 'react'
import { predictAllVisits, type Prediction, type Visit } from '@/engine'
import type { Session } from '@/state/session'
import { asPatient, empty, validation, type FormData } from '@/domain/clinical'
import { percent } from '@/domain/display'
import { text } from '@/i18n/localized'
import { Button } from './button'

type Answers = Record<string, number>

function sum(a: Answers, keys: string[]) {
  return keys.reduce((total, key) => total + (a[key] == null ? 0 : 4 - a[key]), 0)
}

function visitFromAnswers(a: Answers, dia: number): Visit {
  const q3 = 4 - a.q3
  const q12 = 4 - a.q12
  const hasGastro = a.gastro === 1
  return {
    dia,
    bulbar: sum(a, ['q1', 'q2', 'q3']),
    respiratoria: sum(a, ['q10', 'q11']),
    motora: sum(a, ['q4', 'q6', 'q7', 'q8', 'q9']),
    q3, q5b: hasGastro, q12, gastrostomia: hasGastro, vni: false, autoinforme: true,
  }
}

function ResultsPreview({ prediction }: { prediction: Prediction }) {
  if (!prediction.aplica) return <p className="warning">{text.general.notApplicable}</p>
  return <div className="quiz-preview">
    <h3>{text.quiz.preview}</h3>
    <div className="fields">
      {[3, 6, 12].map(month => <div key={month} className="quiz-preview-horizon">
        <strong>{month} {text.general.months}</strong>
        <span>{text.events.solo_gastrostomia}: {percent(prediction.cif[month - 1][0])}</span>
        <span>{text.events.solo_vni}: {percent(prediction.cif[month - 1][1])}</span>
        <span>{text.events.ambos}: {percent(prediction.cif[month - 1][2])}</span>
        <span>{text.events.muerte}: {percent(prediction.cif[month - 1][3])}</span>
        <span>{text.events.sin_evento}: {percent(prediction.S[month - 1])}</span>
      </div>)}
    </div>
  </div>
}

function addOneDay(date: string) {
  const value = new Date(`${date}T12:00:00`)
  value.setDate(value.getDate() + 1)
  return [value.getFullYear(), String(value.getMonth() + 1).padStart(2, '0'), String(value.getDate()).padStart(2, '0')].join('-')
}

export function Questionnaire({ s }: { s: Session }) {
  const steps = text.quiz.items
  const [step, setStep] = useState(0)
  const [answers, setAnswers] = useState<Answers>({})
  const [visitDate, setVisitDate] = useState(() => {
    const last = s.rows.at(-1)?.date
    return last ? addOneDay(last) : new Date().toISOString().slice(0, 10)
  })
  const current = steps[step]
  const completed = step >= steps.length
  const answer = current ? answers[current.key] : undefined

  function choose(value: number) {
    setAnswers(previous => ({ ...previous, [current.key]: value }))
  }

  function prepareVisit() {
    const patient = s.patient
    if (!completed || !patient || !s.predictions.at(-1)?.aplica) return
    const candidate = visitFromAnswers(answers, Math.max(...patient.registros.map(v => v.dia), 0) + 1)
    if (s.demo) {
      const demo = { ...patient, registros: [...patient.registros, candidate] }
      return { preview: predictAllVisits(s.model, demo).at(-1) }
    }
    const next: FormData = {
      ...empty, date: visitDate, age: patient.edad == null ? '' : String(patient.edad),
      months_start: patient.meses_inicio_primera == null ? '' : String(patient.meses_inicio_primera),
      bulbar: String(candidate.bulbar), respiratoria: String(candidate.respiratoria), motora: String(candidate.motora),
      q3: String(candidate.q3), q5b: candidate.q5b ? 'si' : 'no', r3: String(candidate.q12),
      gastrostomia: Boolean(candidate.gastrostomia), vni: false, autoinforme: true,
    }
    const parsed = validation(s.model, s.rows, s.rows.length).safeParse(next)
    if (!parsed.success) return { error: parsed.error.issues[0].message }
    const rows = [...s.rows, parsed.data]
    return { rows, preview: predictAllVisits(s.model, asPatient(rows)).at(-1) }
  }

  const visit = prepareVisit()

  function addToHistory() {
    if (!visit?.rows || s.demo) return
    s.update(visit.rows, s.rows.length)
    window.location.hash = 'familia'
  }

  return <section className="card questionnaire">
    <h3>{text.quiz.title}</h3>
    <p className="muted">{text.quiz.intro}</p>
    {!s.patient && <p className="notice">{text.quiz.standalone}</p>}
    {s.demo && <p className="notice">{text.quiz.readonly}</p>}
    {s.patient && !s.predictions.at(-1)?.aplica && <p className="warning">{text.general.notApplicable}</p>}
    {!completed && current ? <div className="quiz-step stack">
      <label className="field">{text.quiz.progress.replace('{{current}}', String(step + 1)).replace('{{total}}', String(steps.length))}
        <progress value={step + 1} max={steps.length}/>
      </label>
      <fieldset className="quiz-question">
        <legend>{current.key === 'gastro' ? text.quiz.gastro : current.title}</legend>
        <div className="quiz-options">
          {current.options.map((option, index) => <label className="quiz-option" key={option}>
            <input type="radio" name={`question-${step}`} checked={answer === index}
              onChange={() => choose(index)}/><span>{option}</span>
          </label>)}
        </div>
      </fieldset>
      <div className="between">
        <Button type="button" variant="ghost" disabled={step === 0} onClick={() => setStep(value => value - 1)}>{text.quiz.back}</Button>
        <Button type="button" disabled={answer == null} onClick={() => setStep(value => value + 1)}>
          {step < steps.length - 1 ? text.quiz.next : text.quiz.finish}
        </Button>
      </div>
    </div> : <div className="quiz-complete stack">
      <h3>{text.quiz.complete}</h3>
      <p>{text.quiz.subscales}: {text.labels.bulbar} {sum(answers, ['q1','q2','q3'])}/12 · {text.labels.respiratoria} {sum(answers, ['q10','q11'])}/8 · {text.labels.motora} {sum(answers, ['q4','q6','q7','q8','q9'])}/20.</p>
      {visit && !s.demo && <>
        <p className="muted">{text.quiz.source}</p>
        <label className="field">{text.quiz.date}<input type="date" value={visitDate} min={addOneDay(s.rows.at(-1)!.date)}
          onChange={event => setVisitDate(event.target.value)}/></label>
        {visit.error && <p role="alert" className="error">{visit.error}</p>}
      </>}
      {visit?.preview && <ResultsPreview prediction={visit.preview}/>}
      {visit?.rows && <Button type="button" onClick={addToHistory}>{text.quiz.add}</Button>}
      <Button type="button" variant="ghost" onClick={() => { setAnswers({}); setStep(0) }}>{text.quiz.restart}</Button>
    </div>}
    <a href={s.current ? '#familia' : '#formulario'}>{text.general.steps[s.current ? 1 : 0]}</a>
  </section>
}

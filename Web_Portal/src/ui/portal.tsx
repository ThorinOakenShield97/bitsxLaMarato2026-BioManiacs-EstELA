import { ChevronRight, RotateCcw } from 'lucide-react'
import { useSession, type Session } from '@/state/session'
import type { Page } from '@/features/pages'
import { demos } from '@/content/portal'
import { text, limitaciones, exported } from '@/i18n/localized'
import { Link, Quality } from './common'
import { Clinical } from './clinical'
import { Evolution } from './figures'
import { Results } from './results'
import { Questionnaire } from './questionnaire'
import { Science } from './cientifico'
import { Changes, Comparison } from './tools'
import { Button } from './button'

function Actions() {
  return <div className="row"><Link page="formulario"/><Link page="demo"/><Link page="cientifico"/></div>
}

function demoVisitCount(count: number) {
  const template = count === 1 ? text.general.demoOneVisit : text.general.demoVisits
  return template.replace('{{count}}', String(count))
}

function Demonstration({ s }: { s: Session }) {
  return <>
    <p className="demo-intro">{text.general.demoIntro}</p>
    <p className="notice demo-synthetic-note">{text.general.demoSyntheticNote}</p>
    <section className="card demo-cases">
      {demos.map((d,i) => <button key={d.id} type="button" className="choice"
        aria-pressed={s.demo === d} onClick={() => s.choose(d)}>
        <span className="demo-case-copy"><strong>{i + 1}. {exported(d.descripcion)}</strong>
          <small>{demoVisitCount(d.registros.length)} · {exported(d.guion)}</small></span>
        <ChevronRight aria-hidden/>
      </button>)}
    </section>
    {s.demo && <section className="card" aria-live="polite">
      <h2>{text.general.guide}</h2>
      <p className="demo-history">{(s.demo.registros.length === 1 ? text.general.demoSelectedOne : text.general.demoSelected)
        .replace('{{count}}', String(s.demo.registros.length))}</p>
      <p>{exported(s.demo.descripcion)}</p>
      <div className="row">
        <Link page="familia" label={text.general.steps[1]}/>
        <Link page="prediccion" label={text.general.steps[2]}/>
        <Link page={s.predictions.length > 1 ? 'evolucion' : 'calidad'}/>
      </div>
      <Button variant="ghost" onClick={() => s.choose(demos[(demos.indexOf(s.demo!) + 1) % demos.length])}>{text.general.demoNext}</Button>
    </section>}
  </>
}

function Help() {
  return <div className="help-content">
    <section className="card help-overview">
      <h2>{text.general.helpStepsTitle}</h2>
      <p className="help-lead">{text.general.helpIntro}</p>
      <ol className="help-steps">
        {text.general.helpSteps.map((step, index) => <li key={step}>
          <span aria-hidden="true">{index + 1}</span><p>{step}</p>
        </li>)}
      </ol>
    </section>
    <section className="card help-demo-card">
      <div><h2>{text.general.helpDemoTitle}</h2><p>{text.general.helpDemoIntro}</p></div>
      <Button asChild><a href="#demo">{text.general.helpDemoAction}<ChevronRight size={17} aria-hidden="true"/></a></Button>
    </section>
    <section className="card faq-card" aria-labelledby="faq-title">
      <h2 id="faq-title">{text.general.faqTitle}</h2>
      <div className="faq-list">
        {text.general.faqs.map(item => <details className="faq-item" key={item.q}>
          <summary>{item.q}</summary><p>{item.a}</p>
        </details>)}
      </div>
    </section>
  </div>
}

export function Screen({ page, s }: { page: Page; s: Session }) {
  if (page === 'ayuda') return <Help/>
  if (page === 'inicio') return <>
    <section className="card">
      <h2>{text.general.intro}</h2><p>{text.general.purpose}</p><Actions/>
      <p className="notice">{text.general.privacy}</p>
    </section>
    <section className="card"><h2>{text.general.limits}</h2>
      <p className="notice">{text.pro.validationHoldout}</p>
      {limitaciones.map(item => <p key={item}>{item}</p>)}
    </section>
  </>
  if (page === 'demo') return <Demonstration s={s}/>
  if (page === 'formulario') return <Clinical s={s}/>
  if (page === 'cientifico') return <Science s={s}/>
  if (page === 'cuestionario') return <Questionnaire key={JSON.stringify(s.model.center?.delta)} s={s}/>
  if (!s.current && ['calidad','evolucion','cambios','comparacion'].includes(page))
    return <ToolExample page={page} session={s}/>
  if (!s.current) return <div className="card"><p>{text.general.empty}</p><Actions/></div>
  if (page === 'calidad') return <Quality s={s}/>
  if (page === 'evolucion') return <Evolution s={s}/>
  if (page === 'cambios') return <Changes s={s}/>
  if (page === 'comparacion') return <Comparison s={s}/>
  return <Results personal={page === 'familia'} s={s}/>
}

function ToolExample({ page, session }: { page: Page; session: Session }) {
  const example = useSession(session.model, demos[0])
  return <div className="stack">
    <div className="notice between">
      <div><strong>{text.general.synthetic}</strong><p>{exported(example.demo!.descripcion)}</p></div>
      <div className="row">
        <Link page="demo"/>
        <Button onClick={() => { session.choose(example.demo); window.location.hash = 'prediccion' }}>
          {text.general.steps[2]}
        </Button>
      </div>
    </div>
    <Screen page={page} s={example}/>
  </div>
}

export function Banner({ s, showResults }: { s: Session; showResults: boolean }) {
  if (!s.demo) return null
  return <div className="between notice">
    <span><strong>{text.general.synthetic}</strong> · {exported(s.demo.descripcion)}</span>
    <div className="row">
      {showResults && <Link page="prediccion" label={text.general.steps[2]}/>}
      <Button variant="ghost" onClick={() => { s.choose(); window.location.hash = 'demo' }}>
        <RotateCcw size={16} aria-hidden/>{text.general.reset}
      </Button>
      <Button variant="ghost" onClick={() => { s.choose(); window.location.hash = 'formulario' }}>{text.general.exit}</Button>
    </div>
  </div>
}

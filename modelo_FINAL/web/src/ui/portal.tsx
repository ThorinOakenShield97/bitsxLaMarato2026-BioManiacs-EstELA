import { Changes } from './cambios'
import { ChevronRight, RotateCcw } from 'lucide-react'
import type { Session } from '@/state/session'
import type { Page } from '@/features/pages'
import { demos, limitaciones } from '@/content/portal'
import es from '@/i18n/es.json'
import { Link, Quality } from './common'
import { Clinical } from './clinical'
import { Evolution } from './charts'
import { Results } from './results'
import { Button } from './button'

const g = es.general
function Actions() {
  return <div className="row"><Link page="formulario"/><Link page="demo"/></div>
}

function Demonstration({ s }: { s: Session }) {
  return <>
    <p>{g.demoIntro}</p>
    <section className="card">
      {demos.map((d,i) => <button key={d.id} type="button" className="choice"
        aria-pressed={s.demo === d} onClick={() => s.choose(d)}>
        <span>{i + 1}. {d.descripcion}</span><ChevronRight aria-hidden/>
      </button>)}
    </section>
    {s.demo && <section className="card" aria-live="polite">
      <h2>{g.guide}</h2><p>{s.demo.guion}</p>
      <div className="row"><Link page="prediccion"/><Link page="familia"/><Link page="evolucion"/><Link page="calidad"/></div>
      <Button variant="ghost" onClick={() => s.choose(demos[(demos.indexOf(s.demo!) + 1) % demos.length])}>{g.demoNext}</Button>
    </section>}
  </>
}

export function Screen({ page, s }: { page: Page; s: Session }) {
  if (page === 'inicio') return <>
    <section className="card">
      <h2>{g.intro}</h2><p>{g.purpose}</p><Actions/>
      <p className="notice">{g.privacy}</p>
    </section>
    <section className="card"><h2>{g.limits}</h2>
      {limitaciones.map(text => <p key={text}>{text}</p>)}
    </section>
  </>
  if (page === 'demo') return <Demonstration s={s}/>
  if (page === 'formulario') return <Clinical s={s}/>
  if (!s.current) return <div className="card"><p>{g.empty}</p><Actions/></div>
  if (page === 'cambios') return <Changes s={s}/>
  if (page === 'calidad') return <Quality s={s}/>
  if (page === 'evolucion') return <Evolution s={s}/>
  return <Results personal={page === 'familia'} s={s}/>
}

export function Banner({ s }: { s: Session }) {
  if (!s.demo) return null
  return <div className="between notice">
    <span><strong>{g.synthetic}</strong> · {s.demo.descripcion.split(',')[0]}</span>
    <div className="row">
      <Button variant="ghost" onClick={() => { s.choose(); window.location.hash = 'demo' }}>
        <RotateCcw size={16} aria-hidden/>{g.reset}
      </Button>
      <Button variant="ghost" onClick={() => { s.choose(); window.location.hash = 'formulario' }}>{g.exit}</Button>
    </div>
  </div>
}

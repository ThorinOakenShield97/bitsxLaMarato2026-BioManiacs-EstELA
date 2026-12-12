import { useEffect, useRef, useState } from 'react'
import { Building2, ChevronDown, CircleHelp, Plus } from 'lucide-react'
import i18n from '@/i18n'
import type { Session } from '@/state/session'
import { Banner, Screen } from './portal'
import { centerLabel, CenterPicker } from './center'
import { text } from '@/i18n/localized'
import { currentPage, pages, type Page } from '@/features/pages'

const corePages: Page[] = ['formulario', 'familia', 'prediccion']

function requestedPage(): Page {
  const page = currentPage()
  return page === 'inicio' ? 'formulario' : page
}

export function Shell({ s }: { s: Session }) {
  const [page, setPage] = useState(requestedPage)
  const main = useRef<HTMLElement>(null)
  const title = text.pages[page]
  const isHelp = page === 'ayuda'
  const isDemo = page === 'demo'
  const language = i18n.language.startsWith('ca') ? 'ca' : 'es'
  const resultsAvailable = Boolean(s.current?.aplica)
  const activeStep = page === 'familia' ? 1 : page === 'formulario' ? 0 : 2

  useEffect(() => {
    main.current?.scrollTo?.(0, 0)
    document.documentElement.lang = language
    document.title = `${title} · ELA · bitsxLaMarató`
  }, [title, language])

  useEffect(() => {
    function navigate() {
      setPage(requestedPage())
      requestAnimationFrame(() => main.current?.focus())
    }
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])

  return <div className="portal-app">
    <div className="prototype-banner"><span className="status-dot" aria-hidden="true"/>{text.general.prototype}</div>
    <header className="topbar">
      <a className="sr-only focus:not-sr-only focus:absolute focus:z-10" href="#page-title">{text.skip}</a>
      <a className="brand" href="#formulario" aria-label={text.general.brandSubtitle}>
        <span className="brand-mark" aria-hidden="true"><Plus size={22}/></span>
        <span><strong>ELA</strong><small>{text.general.brandSubtitle}</small></span>
      </a>
      <div className="top-actions">
        <span className="privacy-label"><span aria-hidden="true">●</span>{text.general.localCalculation}</span>
        <details className="model-picker">
          <summary className="model-picker-trigger" title={text.general.modelPickerNote}>
            <Building2 size={16} aria-hidden="true"/>
            <span className="model-picker-copy"><small>{text.general.activeModel}</small><strong>{s.center ? text.center.profile : 'PRO-ACT'}</strong></span>
            <ChevronDown size={15} aria-hidden="true"/>
          </summary>
          <div className="model-picker-menu">
            <p className="model-picker-current">{text.general.activeModel}: <strong>{s.center ? centerLabel(s) : 'PRO-ACT'}</strong></p>
            <CenterPicker s={s} triggerLabel={s.center ? text.center.manage : text.center.choose}/>
            <div className="model-picker-future">
              <span>{text.general.hospitalModel}</span>
              <span className="coming-soon">{text.general.comingSoon}</span>
              <small>{text.general.modelPickerNote}</small>
            </div>
          </div>
        </details>
        <a className="help-link" href="#ayuda" aria-current={isHelp ? 'page' : undefined}>
          <CircleHelp size={17} aria-hidden="true"/>{text.general.helpLink}
        </a>
        <label className="language-picker">
          <span className="sr-only">{text.language}</span>
          <select aria-label={text.language} value={language}
            onChange={event => void i18n.changeLanguage(event.target.value)}>
            <option value="es">Castellano</option><option value="ca">Català</option>
          </select>
        </label>
      </div>
    </header>

    <main ref={main} tabIndex={-1} className="portal-main">
      <div className="portal-shell">
        {!isHelp && <section className="portal-intro">
          <div className="intro-copy">
            <p className="eyebrow">{text.general.heroEyebrow}</p>
            <h1>{text.general.heroTitle}</h1>
            <p className="lead">{text.general.heroLead}</p>
          </div>
          <aside className="scope-note">
            <span className="note-icon" aria-hidden="true">i</span>
            <p>{text.general.scope}</p>
          </aside>
        </section>}

        {!isHelp && !isDemo && <nav className="step-nav" aria-label={text.general.stepsLabel}>
          {corePages.map((key, index) => {
            const disabled = index > 0 && !resultsAvailable
            return <a key={key} className={`step${activeStep === index ? ' active' : ''}`}
              href={disabled ? undefined : `#${key}`}
              aria-current={activeStep === index ? 'step' : undefined}
              aria-disabled={disabled || undefined}
              onClick={() => key === page && requestAnimationFrame(() => main.current?.focus())}>
              <span>{index + 1}</span><span>{text.general.steps[index]}</span>
            </a>
          })}
        </nav>}

        <section className="portal-page" aria-labelledby="page-title">
          <div className="section-heading">
            <div><p className="eyebrow">{isHelp ? text.general.helpEyebrow : isDemo ? text.general.demoEyebrow : text.general.stepLabels[activeStep]}</p>
              {isHelp
                ? <h1 id="page-title" className="help-page-title">{title}</h1>
                : <h2 id="page-title">{page === 'formulario' ? text.general.visitDataTitle : title}</h2>}
            </div>
            {page === 'formulario' && <p className="section-explainer">{text.general.formHint}</p>}
          </div>
          <Banner s={s}/>
          {language === 'ca' && <p className="warning">{text.review}</p>}
          <Screen page={page} s={s}/>
        </section>

        <footer className="site-footer">
          <span>{text.footer}</span>
          <div className="footer-links">
            <details className="portal-tools">
              <summary>{text.general.moreTools}</summary>
              <nav aria-label={text.nav} className="portal-tools-links">
                {(Object.keys(pages) as Page[]).filter(key => !corePages.includes(key) && key !== 'ayuda' && key !== 'demo').map(key => {
                  if (key === 'decision' && !s.research) return null
                  const Icon = pages[key]
                  return <a key={key} href={`#${key}`} aria-current={page === key ? 'page' : undefined}>
                    <Icon size={17} aria-hidden="true"/>{text.pages[key]}
                  </a>
                })}
              </nav>
              <small className="model-stamp">{text.general.model} {s.model.version} · SHA-256 {s.model.sha256}</small>
            </details>
            <a href="#cientifico">{text.general.methodContext}</a>
          </div>
        </footer>
      </div>
    </main>
  </div>
}

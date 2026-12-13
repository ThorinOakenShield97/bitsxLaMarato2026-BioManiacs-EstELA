import { useEffect, useRef, useState } from 'react'
import { Building2, ChevronDown, CircleHelp, Check, Palette, Plus } from 'lucide-react'
import i18n from '@/i18n'
import type { Session } from '@/state/session'
import { AccessiblePalette, usePalettePreference } from './palette'
import { Banner, Screen } from './portal'
import { text } from '@/i18n/localized'
import { currentPage, pages, type Page } from '@/features/pages'

const corePages: Page[] = ['formulario', 'familia', 'prediccion']
const toolPages: Page[] = ['inicio', 'calidad', 'evolucion', 'cambios', 'comparacion', 'cientifico', 'demo', 'ayuda']

function requestedPage(): Page {
  const page = currentPage()
  if (page === 'informe') return 'prediccion'
  return page === 'inicio' ? 'formulario' : page
}

export function Shell({ s }: { s: Session }) {
  const [page, setPage] = useState(requestedPage)
  const { enabled, toggle } = usePalettePreference()
  const main = useRef<HTMLElement>(null)
  const title = text.pages[page]
  const isHelp = page === 'ayuda'
  const isDemo = page === 'demo'
  const isCore = corePages.includes(page)
  const language = i18n.language.startsWith('ca') ? 'ca' : 'es'
  const resultsAvailable = Boolean(s.current)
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

  return <div className="portal-app" data-palette={enabled ? "accessible" : "default"}>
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
            <span className="model-picker-copy"><small>{text.general.activeModel}</small><strong>PRO-ACT</strong></span>
            <ChevronDown size={15} aria-hidden="true"/>
          </summary>
          <div className="model-picker-menu">
            <p className="model-picker-current">{text.general.activeModel} · PRO-ACT<br/><strong>{s.model.nombre}</strong></p>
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
        <div className="display-controls">
          <button type="button" className="palette-toggle" aria-pressed={enabled} onClick={toggle}
            title={enabled ? text.access.paletteOff : text.access.paletteOn}>
            <Palette aria-hidden size={18}/>{text.access.palette}
            {enabled && <Check size={16} aria-hidden/>}
          </button>
          <label className="language-picker">
          <span className="sr-only">{text.language}</span>
          <select aria-label={text.language} value={language}
            onChange={event => void i18n.changeLanguage(event.target.value)}>
            <option value="es">Castellano</option><option value="ca">Català</option>
          </select>
          </label>
        </div>
      </div>
    </header>

    <main ref={main} tabIndex={-1} className="portal-main">
      <div className="portal-layout">
        <aside className="portal-sidebar" aria-label={text.general.moreTools}>
          <h2>{text.general.moreTools}</h2>
          <nav aria-label={text.nav}>
            {toolPages.map(key => {
              const Icon = pages[key]
              const target = key === 'inicio' ? 'formulario' : key
              return <a key={key} href={`#${target}`} aria-current={page === key || (key === 'inicio' && page === 'formulario') ? 'page' : undefined}>
                <Icon size={17} aria-hidden="true"/><span>{text.pages[key]}</span>
              </a>
            })}
          </nav>
          <small className="model-stamp">{text.general.model} {s.model.version} · SHA-256 {s.model.sha256}</small>
        </aside>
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

        {isCore && <nav className="step-nav" aria-label={text.general.stepsLabel}>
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
            <div><p className="eyebrow">{isHelp ? text.general.helpEyebrow : isDemo ? text.general.demoEyebrow : isCore ? text.general.stepLabels[activeStep] : text.general.moreTools}</p>
              {isHelp
                ? <h1 id="page-title" className="help-page-title">{title}</h1>
                : <h2 id="page-title">{page === 'formulario' ? text.general.visitDataTitle : title}</h2>}
            </div>
            {page === 'formulario' && <p className="section-explainer">{text.general.formHint}</p>}
          </div>
          <Banner s={s} showResults={!isCore && !isDemo}/>
          {language === 'ca' && <p className="warning">{text.review}</p>}
          <AccessiblePalette.Provider value={enabled}>
            <Screen key={page === "comparacion" ? page : s.demo?.id ?? "session"} page={page} s={s}/>
          </AccessiblePalette.Provider>
        </section>

        <footer className="site-footer">
          <span>{text.footer}</span>
          <div className="footer-links">
            <a href="#cientifico">{text.general.methodContext}</a>
          </div>
        </footer>
        </div>
      </div>
    </main>
  </div>
}

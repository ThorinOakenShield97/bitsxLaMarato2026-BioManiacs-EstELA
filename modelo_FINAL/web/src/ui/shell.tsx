import { CenterPicker } from './center'
import i18n from '@/i18n'
import { useEffect, useRef, useState } from 'react'
import { Activity, Menu } from 'lucide-react'
import type { Session } from '@/state/session'
import { Banner, Screen } from './portal'
import { text } from '@/i18n/localized'
import { Button } from '@/ui/button'
import { currentPage, pages, type Page } from '@/features/pages'

export function Shell({ s }: { s: Session }) {
  const [page, setPage] = useState(currentPage)
  const [open, setOpen] = useState(false)
  const menu = useRef<HTMLButtonElement>(null)
  const main = useRef<HTMLElement>(null)
  const title = text.pages[page]
  const language = i18n.language

  useEffect(() => {
    main.current?.scrollTo?.(0,0)
    document.documentElement.lang = language
    document.title = `${title} · ELA · bitsxLaMarató`
  }, [title, language])

  useEffect(() => {
    function navigate() {
      setPage(currentPage())
      setOpen(false)
      requestAnimationFrame(() => main.current?.focus())
    }
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])

  useEffect(() => {
    if (open) document.querySelector<HTMLElement>('#sections a[aria-current]')?.focus()
  }, [open])

  return (
    <div className="grid h-dvh grid-rows-[auto_minmax(0,1fr)_auto]">
      <header className="flex items-center justify-between gap-2 border-b border-border bg-white px-4 py-3 md:px-7">
        <Button className="sr-only focus:not-sr-only focus:absolute focus:z-10" onClick={() => {
          setOpen(false)
          requestAnimationFrame(() => main.current?.focus())
        }}>
          {text.skip}
        </Button>
        <div className="flex items-center gap-2 text-xl font-bold text-primary">
          <Activity aria-hidden /> ELA
          <span className="hidden text-sm font-medium text-slate-600 sm:inline">bitsxLaMarató</span>
        </div>
        <Button variant="ghost" ref={menu} className="md:hidden" aria-expanded={open} aria-controls="sections"
          onClick={() => setOpen(!open)}>
          <Menu size={18} aria-hidden />{text.nav}
        </Button>
        <CenterPicker s={s}/>
        <div className="flex" role="group" aria-label={text.language}>
          {(["es","ca"] as const).map(lang => <Button key={lang} lang={lang} aria-label={lang.toUpperCase() + ' · ' + text.languages[lang]}
            aria-pressed={i18n.language === lang} variant={i18n.language === lang ? "default" : "ghost"}
            onClick={() => void i18n.changeLanguage(lang)}>{lang.toUpperCase()}</Button>)}
        </div>
      </header>
      <div className="grid min-h-0 md:grid-cols-[17rem_minmax(0,1fr)]">
        <nav onKeyDown={e => {
          if (open && e.key === 'Escape') { setOpen(false); menu.current?.focus() }
        }} id="sections"  aria-label={text.nav}
          className={`${open ? 'block' : 'hidden'} overflow-y-auto border-r border-border bg-white p-4 md:block`}>
          {(Object.keys(pages) as Page[]).map(key => {
            if (key === 'decision' && !s.research) return null
            const Icon = pages[key]
            return (
              <Button key={key} asChild variant={page === key ? 'default' : 'ghost'}
                className="mb-1 flex justify-start">
                <a href={`#${key}`} aria-current={page === key ? 'page' : undefined}
                  onClick={() => {
                    setOpen(false)
                    if (page === key) requestAnimationFrame(() => main.current?.focus())
                  }}>
                  <Icon aria-hidden size={19} />{text.pages[key]}
                </a>
              </Button>
            )
          })}
        </nav>
        <main ref={main} tabIndex={-1} className={`${open ? 'hidden' : ''} min-w-0 overflow-auto p-4 focus-visible:-outline-offset-4 md:block md:p-8`}>
          <div className="stack mx-auto max-w-5xl">
            <h1>{title}</h1>
            {i18n.language === "ca" && <p className="warning">{text.review}</p>}
            <Banner s={s}/>
            <Screen page={page} s={s}/>
          </div>
        </main>
      </div>
      <footer className="max-h-[35dvh] overflow-auto border-t border-border bg-white px-5 py-3 text-center text-sm text-slate-700">
        {text.footer}
        <p className="mt-1 break-all text-xs">{text.general.model} {s.model.version} · SHA-256 {s.model.sha256}</p>
      </footer>
    </div>
  )
}

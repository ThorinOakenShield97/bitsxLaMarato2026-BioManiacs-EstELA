import { useEffect, useRef, useState } from 'react'
import { Activity, Menu } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/ui/button'
import { currentPage, pages, type Page } from '@/features/pages'

export function App() {
  const { t, i18n } = useTranslation()
  const [page, setPage] = useState(currentPage)
  const [open, setOpen] = useState(false)
  const main = useRef<HTMLElement>(null)
  const title = t(`pages.${page}`)

  useEffect(() => {
    document.documentElement.lang = i18n.language
    document.title = `${title} · ELA · bitsxLaMarató`
  }, [title, i18n.language])

  useEffect(() => {
    function navigate() {
      setPage(currentPage())
      setOpen(false)
      main.current?.focus()
    }
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])

  return (
    <div className="grid h-dvh grid-rows-[auto_minmax(0,1fr)_auto]">
      <header className="flex items-center justify-between gap-2 border-b border-border bg-white px-4 py-3 md:px-7">
        <Button className="sr-only focus:not-sr-only focus:absolute focus:z-10" onClick={() => {
          setOpen(false)
          requestAnimationFrame(() => main.current?.focus())
        }}>
          {t('skip')}
        </Button>
        <div className="flex items-center gap-2 text-xl font-bold text-primary">
          <Activity aria-hidden /> ELA
          <span className="hidden text-sm font-medium text-slate-600 sm:inline">bitsxLaMarató</span>
        </div>
        <Button variant="ghost" className="md:hidden" aria-expanded={open} aria-controls="sections"
          onClick={() => setOpen(!open)}>
          <Menu size={18} aria-hidden />{t('nav')}
        </Button>
        <div role="group" aria-label={t('language')} className="flex rounded-lg border border-border">
          {(['es', 'ca'] as const).map(lang => (
            <Button key={lang} lang={lang} aria-pressed={i18n.language === lang}
              aria-label={t(`languages.${lang}`)}
              variant={i18n.language === lang ? 'default' : 'ghost'}
              onClick={() => void i18n.changeLanguage(lang)}>
              {lang.toUpperCase()}
            </Button>
          ))}
        </div>
      </header>
      <div className="grid min-h-0 md:grid-cols-[17rem_1fr]">
        <nav id="sections" aria-label={t('nav')}
          className={`${open ? 'block' : 'hidden'} overflow-y-auto border-r border-border bg-white p-4 md:block`}>
          {(Object.keys(pages) as Page[]).map(key => {
            const Icon = pages[key]
            return (
              <Button key={key} asChild variant={page === key ? 'default' : 'ghost'}
                className="mb-1 flex justify-start">
                <a href={`#${key}`} aria-current={page === key ? 'page' : undefined}
                  onClick={() => setOpen(false)}>
                  <Icon aria-hidden size={19} />{t(`pages.${key}`)}
                </a>
              </Button>
            )
          })}
        </nav>
        <main ref={main} tabIndex={-1} className={`${open ? 'hidden' : ''} overflow-auto p-6 focus-visible:-outline-offset-4 md:block md:p-10`}>
          <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
        </main>
      </div>
      <footer className="max-h-[35dvh] overflow-auto border-t border-border bg-white px-5 py-3 text-center text-sm text-slate-700">
        {t('footer')}
      </footer>
    </div>
  )
}

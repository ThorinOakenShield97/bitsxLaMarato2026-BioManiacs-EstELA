import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import es from './es.json'
import ca from './ca.json'
import en from './en.json'

export const resources = {
  es: { translation: es },
  ca: { translation: ca },
  en: { translation: en },
} satisfies Record<string, { translation: typeof es }>

export function language(code = i18n.language) {
  const base = code?.split('-')[0]
  return base === 'ca' || base === 'en' ? base : 'es'
}

void i18n.use(initReactI18next).init({
  resources,
  lng: 'es',
  fallbackLng: 'es',
  interpolation: { escapeValue: false },
})

export default i18n

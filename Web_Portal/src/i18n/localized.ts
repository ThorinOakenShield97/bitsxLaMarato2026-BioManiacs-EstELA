import caExports from './exports.ca.json'
import enExports from './exports.en.json'
import i18n, { language, resources } from './index'
import esLimits from '../../model/textos/limitaciones_es.json'
import caLimits from '../../model/textos/limitaciones_ca.json'
import enLimits from '../../model/textos/limitaciones_en.json'

const limits = { es: esLimits, ca: caLimits, en: enLimits }

function localized(code: string) {
  const lang = language(code)
  const text = resources[lang].translation
  return { text, limitaciones: limits[lang].limitaciones, avisos: text.warnings }
}

export let { text, limitaciones, avisos } = localized(i18n.language)
i18n.on('languageChanged', lang => {
  ({ text, limitaciones, avisos } = localized(lang))
})

export function exported(value: string) {
  const lang = language()
  if (lang === 'en') return Object.hasOwn(enExports, value) ? enExports[value as keyof typeof enExports] : value
  if (lang !== 'ca') return value
  return Object.entries(caExports).reduce((s, [from, to]) => s.replaceAll(from, to), value)
}

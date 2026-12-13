import translations from './exports.ca.json'
import i18n from './index'
import es from './es.json'
import ca from './ca.json'
import esLimits from '../../model/textos/limitaciones_es.json'
import caLimits from '../../model/textos/limitaciones_ca.json'

function resources(lang: string) {
  const catalan = lang === 'ca'
  return {
    text: (catalan ? ca : es) as typeof es,
    limitaciones: (catalan ? caLimits : esLimits).limitaciones,
    avisos: (catalan ? ca : es).warnings,
  }
}

export let { text, limitaciones, avisos } = resources(i18n.language)
i18n.on('languageChanged', lang => {
  ({ text, limitaciones, avisos } = resources(lang))
})

export function exported(value: string) {
  if (i18n.language !== 'ca') return value
  return Object.entries(translations).reduce((s, [from, to]) => s.replaceAll(from, to), value)
}

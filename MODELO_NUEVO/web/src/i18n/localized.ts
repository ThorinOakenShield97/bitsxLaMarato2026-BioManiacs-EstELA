import translations from './exports.ca.json'
import i18n from './index'
import es from './es.json'
import ca from './ca.json'
import esScale from '../../model/textos/alsfrs_r_es.json'
import caScale from '../../model/textos/alsfrs_r_ca.json'
import esWarnings from '../../model/textos/avisos_es.json'
import caWarnings from '../../model/textos/avisos_ca.json'
import esLimits from '../../model/textos/limitaciones_es.json'
import caLimits from '../../model/textos/limitaciones_ca.json'

function resources(lang: string) {
  const catalan = lang === 'ca'
  const text: typeof es = catalan ? ca : es
  return {
    text, scale: catalan ? caScale : esScale,
    avisos: (catalan ? caWarnings : esWarnings).avisos,
    limitaciones: (catalan ? caLimits : esLimits).limitaciones,
  }
}

export let { text, scale, avisos, limitaciones } = resources(i18n.language)
i18n.on('languageChanged', lang => {
  ({ text, scale, avisos, limitaciones } = resources(lang))
})


// Los valores numéricos y nombres de las demos vienen del fichero original.
export function exported(value: string) {
  if (i18n.language !== 'ca') return value
  return Object.entries(translations).reduce((s,[from,to]) => s.replaceAll(from,to),value)
}

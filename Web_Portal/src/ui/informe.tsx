import { useContext } from 'react'
import { AccessiblePalette } from './palette'
import { Download, Printer } from 'lucide-react'
import { renderToStaticMarkup } from 'react-dom/server.browser'
import type { Session } from '@/state/session'
import { months, portalName } from '@/content/portal'
import { number, percent, probabilities } from '@/domain/display'
import { avisos, exported, text, limitaciones } from '@/i18n/localized'
import { Button } from './button'
import { ProfileNote } from './training'
import { Graphic, cumulative, longitudinal } from './figures'
import { label } from './common'

type ReportProps = { s: Session; horizon: number }
type Selection = ReportProps & { accessible: boolean }
const styles = `
:root{--accent:#943631;--ink:#302b32;--tint:#f8edeb;--wash:#f7f6f5;--line:#e2dedd}
:root[data-palette=accessible]{--accent:#005b91;--ink:#14324e;--tint:#e7f2fc;--wash:#f3f6f7;--line:#889aa9}
header strong{color:var(--accent)}
body{font:16px/1.5 system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:var(--ink);background:var(--wash)}
section,figure{margin:1rem 0;padding:1rem;background:white;border:1px solid var(--line);border-radius:14px;overflow:auto}
h1,h2{line-height:1.2}h2{font-size:1.2rem}th,td{text-align:left;padding:.45rem;border-bottom:1px solid var(--line)}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
[data-selected=true],aside{background:var(--tint);font-weight:600}aside{padding:1rem}
svg{max-width:640px;display:block;margin:auto}a{color:var(--accent)}small{overflow-wrap:anywhere}
@media print{body{margin:0;background:white;font-size:10pt}section,figure{break-inside:avoid;overflow:visible}
a{display:none}svg{max-width:155mm}h2{break-after:avoid}}
`

function reportDocument({s,horizon,accessible}: Selection) {
  const v = s.current!
  const figures = [...(v.aplica ? [cumulative(v,horizon)] : []), ...longitudinal(s,horizon,s.index+1)]
  const images = figures.map(f => ({id:f.id,title:f.title,svg:renderToStaticMarkup(<Graphic f={f} accessible={accessible}/>)}))
  return '<!doctype html>' + renderToStaticMarkup(<html lang={document.documentElement.lang} data-palette={accessible ? "accessible" : "default"}>
    <head><meta charSet="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/>
      <title>{`${portalName} · ${text.report.title}`}</title><style>{styles}</style></head>
    <body>
      <header><strong>{portalName}</strong> · {text.general.brandSubtitle}</header>
      <h1>{text.report.title} · {s.names[s.index]}</h1>
      {s.demo && <aside>{text.general.synthetic} · {exported(s.demo.descripcion)}</aside>}
      <ProfileNote model={s.model}/>
      <p>{text.general.prototype}</p><p>{text.general.scope}</p>
      <section><h2>{text.general.dataStatus}</h2>
        <p>{text.report.source} · {s.demo ? text.general.synthetic : v.visita_agregada.autoinforme ? text.form.autoinforme : text.report.clinical}</p>
        <table><tbody>{s.model.metadata.variables.map(({id}) => {
          const value = v.variables_derivadas[id]
          return <tr key={id}><th>{label(id)}</th><td>{value == null ? text.general.noValue : number(value)}
            {id === 'vc' && ' ' + (v.variables_derivadas.vc_tipo ?? '')}</td></tr>
        })}</tbody></table>
        <p>{text.general.imputed} · {s.quality[s.index].imputadas.map(label).join(', ') || text.general.none}</p>
        {v.avisos.map((w,i) => <p key={i}>{'variable' in w && w.variable && label(w.variable)+' · '}{avisos[w.codigo]}</p>)}
      </section>
      {v.aplica ? <section><h2>{text.pro.horizonTable} · {horizon} {text.general.months}</h2>
        <table><thead><tr><th>{text.pro.cause}</th>{months.map(m=><th key={m} data-selected={m===horizon}>{m} {text.general.months}</th>)}</tr></thead>
          <tbody>{[text.events.sin_evento,...text.pro.causes,text.family.resp].map((name,i)=>
            <tr key={name}><th>{name}</th>{months.map(m=><td key={m} data-selected={m===horizon}>
              {percent(i === 5 ? v.p_respiracion_antes_o_a_la_vez[m-1] : probabilities(v,m)[i])}</td>)}</tr>)}</tbody>
        </table><p>{text.pro.sumNote}</p></section> : <aside>{text.general.notApplicable}</aside>}
      <p>{text.pro.visitNote} {text.pro.sparse}</p>
      {images.map(({id,title,svg})=><figure key={id}>
        <div dangerouslySetInnerHTML={{__html:svg}}/>
        <a download={id+'.svg'} href={'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg)}>{text.report.chart} · {title} (SVG)</a>
      </figure>)}
      <section><h2>{text.general.limits}</h2><p>{text.pro.validationHoldout}</p>
        <ul>{limitaciones.map(item=><li key={item}>{item}</li>)}</ul>
        <small>{s.model.nombre} · {s.model.version} · SHA-256 {s.model.sha256}</small>
      </section>
    </body>
  </html>)
}

function download(selection: Selection) {
  const link = document.createElement('a')
  link.download = `${text.report.filePrefix}-${portalName}-${selection.s.demo ? 'demo-' : ''}v${selection.s.index+1}-${selection.horizon}m.html`
  link.href = URL.createObjectURL(new Blob([reportDocument(selection)], {type:'text/html;charset=utf-8'}))
  link.click()
  window.setTimeout(()=>URL.revokeObjectURL(link.href), 5000)
}

function printReport(selection: Selection) {
  const frame = document.createElement('iframe')
  frame.title = `${portalName} · ${text.report.title}`
  frame.style.cssText = 'position:fixed;left:-10000px;top:0;width:900px;height:1px;border:none'
  frame.onload = () => {
    const target = frame.contentWindow!
    target.onafterprint = () => frame.remove()
    target.print()
  }
  frame.srcdoc = reportDocument(selection)
  document.body.append(frame)
}

export function ReportActions(props: ReportProps) {
  const selection = { ...props, accessible: useContext(AccessiblePalette) }
  return <div className="between report-actions">
    <p className="muted">{text.report.review}</p>
    <div className="row">
      <Button variant="ghost" onClick={()=>printReport(selection)}><Printer size={17} aria-hidden/>{text.report.print}</Button>
      <Button onClick={()=>download(selection)}><Download size={18} aria-hidden/>{text.report.downloadHtml} · HTML</Button>
    </div>
  </div>
}

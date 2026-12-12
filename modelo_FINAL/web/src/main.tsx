import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './i18n'
import './ui/theme.css'
import es from './i18n/es.json'
import { App } from './App'
import { loadBundledModel } from './content/model'

const root = createRoot(document.getElementById('root')!)
root.render(<p role="status">{es.general.loading}</p>)
loadBundledModel().then(model => {
  root.render(<StrictMode><App model={model}/></StrictMode>)
}).catch(() => root.render(<p role="alert">{es.errors.load}</p>))

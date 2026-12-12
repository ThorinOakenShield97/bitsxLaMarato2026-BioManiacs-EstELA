import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'

function App() {
  return (
    <main className="grid min-h-screen place-items-center bg-slate-950 p-6 text-white">
      <h1 className="text-center text-4xl font-bold tracking-tight">
        Bits x La Marató <span className="text-teal-300">2026</span>
      </h1>
    </main>
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)

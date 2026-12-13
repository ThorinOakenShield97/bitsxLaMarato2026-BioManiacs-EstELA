import { createContext, useState } from 'react'

export const AccessiblePalette = createContext(false)
const preference = 'ela.palette'

// Orden del modelo: sin evento, gastrostomía, VNI, ambas, fallecimiento.
export const accessibleColors = ['#78838e', '#b74900', '#006ba6', '#894592', '#15191f']
const symbols = [
  'M0 -5a5 5 0 1 0 0 10a5 5 0 1 0 0 -10Z',
  'M-5 -5H5V5H-5Z',
  'M0 -6L6 5H-6Z',
  'M0 -6L6 0L0 6L-6 0Z',
  'M-2 -6H2V-2H6V2H2V6H-2V2H-6V-2H-2Z',
]

export function Marker({ index, x=0, y=0, scale=1, fill }: { index: number; x?: number; y?: number; scale?: number; fill?: string }) {
  return <path transform={`translate(${x} ${y}) scale(${scale})`} d={symbols[index]} fill={fill ?? accessibleColors[index]}/>
}

export function usePalettePreference() {
  const [enabled,setEnabled] = useState(() => {
    try { return localStorage.getItem(preference) === 'accessible' }
    catch { return false }
  })
  function toggle() {
    setEnabled(!enabled)
    try { localStorage.setItem(preference, enabled ? 'default' : 'accessible') }
    catch { /* La selección sigue disponible en memoria si se bloquea el almacenamiento. */ }
  }
  return { enabled, toggle }
}

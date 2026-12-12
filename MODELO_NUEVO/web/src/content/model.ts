import modelUrl from '../../model/modelo_web.json?url&inline'
import checksum from '../../model/modelo_web.json.sha256?raw'
import { loadModel } from '@/engine'

/** Vite incluye los bytes en el bundle. No se realizan peticiones de red. */
export function loadBundledModel() {
  const encoded = modelUrl.split(';base64,')[1]
  if (!encoded) throw new Error('El modelo no está incluido en la aplicación')
  return loadModel(Uint8Array.from(atob(encoded), c => c.charCodeAt(0)), checksum)
}

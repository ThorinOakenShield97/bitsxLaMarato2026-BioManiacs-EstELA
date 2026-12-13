import modelUrl from '../../model/xgboost/model.json?url&inline'
import checksum from '../../model/xgboost/model.json.sha256?raw'
import config from '../../model/xgboost/config.json'
import metadata from '../../model/xgboost/manifest.json'
import metrics from '../../model/resultados/resumen_xgboost.json'
import { loadModel, type Model } from '@/engine'

/** El booster y su configuración se incluyen en el bundle; no se consultan servidores externos. */
export function loadBundledModel() {
  const encoded = modelUrl.split(';base64,')[1]
  if (!encoded) throw new Error('El modelo XGBoost no está incluido en la aplicación')
  return loadModel(Uint8Array.from(atob(encoded), c => c.charCodeAt(0)), checksum, config,
    metadata as Model['metadata'], metrics as Model['metricas'])
}

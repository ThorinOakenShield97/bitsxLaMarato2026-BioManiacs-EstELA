# MODELO_WEB

Portal web basado en el diseño de `MODELO_NUEVO/web`, con inferencia local del modelo **XGBoost M3 · 7 variables** exportado desde `XGBoost_7v_model`.

## Ejecutar en local

Requiere Node.js 22.12 o posterior. Desde esta carpeta:

```bash
npm ci
npm run dev
```

Para generar la versión estática:

```bash
npm run build
npm run preview
```

## Integración del modelo

El artefacto `model/xgboost/model.json` y su configuración se incorporan al bundle; las predicciones se calculan en el navegador. `model.json.sha256` permite verificar la huella antes de habilitar los resultados. El portal conserva el orden y las reglas de las siete entradas del modelo, la imputación y normalización exportadas, y calcula las probabilidades mensuales hasta 12 meses.

El formulario conserva las visitas y datos usados por el diseño original. La capacidad vital y el peso son opcionales; los datos ausentes se imputan según la configuración entrenada y se muestran como tales. Los datos no se envían a un servidor.

## Alcance

Es un prototipo de investigación basado en PRO-ACT. No tiene validación externa y predice eventos registrados en la cohorte, no necesidad clínica ni decisiones de tratamiento. Las métricas mostradas corresponden a evaluación interna y deben interpretarse con esa limitación. Véase `model/textos/limitaciones_es.json` y `model/resultados/resumen_xgboost.json`.

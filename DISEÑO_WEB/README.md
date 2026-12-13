# EstELA · Anticipar para acompañar

EstELA es un portal para que pacientes, familias y profesionales conversen sobre respiración y nutrición en la ELA. Conserva el diseño de [MLR_19v/web](../MLR_19v/web/) y calcula las estimaciones en el navegador con el modelo **XGBoost M3 · 7 variables** de [XGBoost_7v](../XGBoost_7v/).

El selector de la cabecera permite cambiar entre castellano, catalán e inglés sin perder la visita seleccionada. Los informes se generan en el idioma activo.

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

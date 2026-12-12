# modelo_FINAL

Modelo final del equipo para el Reto 1 ELA de bitsxLaMarató 2026. Predice de forma dinámica,
actualizándose en cada visita, la gastrostomía, la ventilación no invasiva (VNI) y la muerte como
riesgos competitivos, y responde a la pregunta: ¿la respiración se deteriorará antes que la
nutrición?

**De dónde sale:**
- **Base:** el pipeline de `modelo_DAVID_CLAUDE_OPUS/` (modelo landmark multinomial
  interpretable).
- **De zhip** (`modelo_zhip/`), probadas con una ablación de criterio fijado de antemano: variables
  candidatas para la VNI, la idea del evento siguiente (aquí solo descriptiva) y el modelo como
  retador.
- **De Thorin** (`modelo_THORIN_CODEX/`): el respaldo L2 si MNLogit no converge y el Brier en la
  comparación con Lizio.

Detalle, ablación, comparación y limitaciones: **`results/modelo_final.md`**. Decisiones: sección
"Modelo final" de `../AGENT_CONTEXT.md`.

## Requisitos
- PRO-ACT en `../Datasets/2026_07_28_PROACT_ALL_FORMS/` respecto a la raíz del repo (o
  `PROACT_DATA_DIR`). Para la voz, VOC-ALS en
  `../Datasets/07Dic2026_Synapse_VOC-ALS_bitsxLaMarató2026/` (o `VOC_ALS_DIR`).
- `.venv` en la raíz del repo con pandas, numpy, pyarrow, statsmodels, scikit-learn, lifelines,
  matplotlib, streamlit, plotly (y parselmouth y openpyxl para la voz).
- Todas las rutas se calculan desde cada script (`Path(__file__)`): se puede ejecutar desde
  cualquier directorio.
- `11_comparacion_ensemble.py` lee, solo en lectura, las predicciones fuera de fold de
  `modelo_DAVID_CLAUDE_OPUS/data/processed/` y `modelo_zhip/gastrostomia-als/artifacts/`.

## Orden de ejecución (desde la raíz del repo)
```bash
P=".venv/bin/python modelo_FINAL/src"
$P/01_preparar_datos.py              # visitas y eventos (+ fuerza de prensión y pendiente respiratoria de 3 meses)
$P/02_tabla_persona_mes.py           # tabla del modelo mensual (comparación)
$P/02_tabla_landmarks.py             # tabla de landmarks + comprobaciones de etiquetas
$P/03_modelo_multinomial.py          # modelo mensual (comparación)
$P/03_modelo_landmark.py             # MODELO FINAL (bloques fijados en BLOQUES_FINAL) -> JSON de la app
$P/03b_ablacion.py                   # ablación de los bloques de zhip (justifica BLOQUES_FINAL)
$P/04_sensibilidad_ventana_muerte.py
$P/05_robustez.py                    # sensibilidad solo gastrostomía, Lizio (con Brier), subgrupos
$P/06_utilidad_clinica.py            # curvas de decisión
$P/07_voz_features.py && $P/08_voz_modelo.py && $P/09_voz_degradacion.py   # voz (opcional)
$P/10_evento_siguiente.py            # evento siguiente (descriptivo; añade cifras al JSON)
$P/11_comparacion_ensemble.py        # David / zhip / final / ensemble en la misma población
$P/12_validacion_interna_externa.py # dejar un grupo fuera (orígenes aproximados) + metaanálisis
$P/export_web.py                    # exporta web/model/ (modelo, golden, resultados agregados) con comprobaciones
.venv/bin/python modelo_FINAL/tests/test_app.py   # el motor de la app reproduce 03 (< 1e-9)
```
`10` debe ejecutarse **después** de `03`, porque añade la clave `evento_siguiente` al JSON.

## App
```bash
cd modelo_FINAL && ../.venv/bin/streamlit run app/app.py
```
Solo lee `results/modelo_coeficientes.json` y resultados agregados de `results/` y `docs/`; nunca
`data/processed/`. Pacientes de ejemplo inventados. Lo introducido vive solo en la sesión.

## Datos y git
`data/` y los patrones `*.parquet`, `*.pkl` y `*.npz` están en el `.gitignore`. En `results/` y
`docs/` solo hay agregados. El modelo de voz (`data/processed/modelo_voz.json`) no se publica hasta
confirmar las condiciones de VOC-ALS con IDIBELL.

## Validación externa federada
`validacion_externa/`: `validar.py` (solo métricas agregadas, n >= 20), datos sintéticos de prueba
(`crear_sintetico.py`) y README en castellano e inglés con las equivalencias de ASSESS ALL ALS.

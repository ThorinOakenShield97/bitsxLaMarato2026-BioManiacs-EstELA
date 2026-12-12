# modelo_FINAL

## Rama independiente MODELO_NUEVO: holdout 2/3–1/3

Esta carpeta se copió íntegramente desde `modelo_FINAL/` para trabajar aislados; el original
permanece intacto. Los datos brutos PRO-ACT y Parquet intermedios no se incluyen en Git.

El análisis solicitado se ejecuta desde la raíz del repositorio:

```bash
python3 MODELO_NUEVO/src/13_holdout_2_3.py
python3 MODELO_NUEVO/src/14_benchmark_peg_binario.py
```

El script divide pacientes por `subject_id` (semilla 42), entrena con 2/3 y reserva 1/3. Evalúa
ROC AUC acumulativa a 6 y 12 meses en la primera visita de cada paciente de test; informa casos,
controles, n evaluable e IC95% bootstrap por paciente en `results/holdout_2_3_auc.md/.json`.
Excluye del AUC a quienes se censuran antes del horizonte y considera los eventos competitivos
como controles para cada causa.

El benchmark binario inspirado en Lizio se ejecuta con el mismo split mediante
`src/14_benchmark_peg_binario.py`; su informe agregado es `results/benchmark_lizio_afpm.md`.
La compatibilidad entre PRO-ACT y VOC-ALS y la ruta para su uso están descritas en
[`docs/compatibilidad_proact_vocals.md`](docs/compatibilidad_proact_vocals.md).

Para regenerar la preparación y el análisis (ajusta `PROACT_DATA_DIR` a la ubicación local de los
CSV):

```bash
PROACT_DATA_DIR=/ruta/a/PRO-ACT/ .venv/bin/python MODELO_NUEVO/src/01_preparar_datos.py
.venv/bin/python MODELO_NUEVO/src/02_tabla_landmarks.py
.venv/bin/python MODELO_NUEVO/src/13_holdout_2_3.py
```

## Resultado actual

PRO-ACT aportó 5.152 pacientes: 3.434 para entrenamiento y 1.718 para test. En la primera visita
del test, el AUC de respiración antes o a la vez fue **0,705 (IC95% 0,664–0,743)** a 6 meses y
**0,713 (0,680–0,745)** a 12 meses. La evaluación incluye Aalen–Johansen/ICI, Brier IPCW y
matriz de confusión/F1 IPCW con regla argmax predefinida. Los resultados completos están en
[`results/holdout_2_3_auc.md`](results/holdout_2_3_auc.md); el detalle metodológico está en
[`docs/holdout_2_3.md`](docs/holdout_2_3.md).

El holdout ofrece una sola estimación sensible a la partición; por eso guarda la semilla y no se
presenta como validación externa. Esta rama implementa el holdout solicitado, sin afirmar que la
validación cruzada sea intrínsecamente inválida. Los Parquet generados permanecen localmente en
`data/processed/` y están ignorados por Git.

El benchmark binario dio ROC AUC temporal IPCW **0,833** (IC95% 0,792–0,871), F1 IPCW **0,367**
(IC95% 0,315–0,420) con corte Youden 0,085 elegido dentro del entrenamiento; Brier IPCW 0,0628.
Es exploratorio: usa la detección de gastrostomía por ALSFRS-R como proxy de PEG y PRO-ACT no
permite confirmar la postura sentada de FVC usada por AF-PM.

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

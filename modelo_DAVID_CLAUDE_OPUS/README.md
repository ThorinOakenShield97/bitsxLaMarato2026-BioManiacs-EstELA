# modelo_DAVID_CLAUDE_OPUS

Modelo de David (hecho con Claude Code, Opus) para el Reto 1 ELA de bitsxLaMarató 2026.
Es una **predicción dinámica, actualizada en cada visita, de gastrostomía, ventilación no
invasiva (VNI) y muerte como riesgos competitivos**, con PRO-ACT. Responde a esta pregunta: ¿la
respiración se deteriorará antes que la nutrición?

- **Modelo principal (super-landmarking en tiempo discreto).** Cada visita sin evento previo es
  un punto de predicción t0. Una regresión logística multinomial predice, mes a mes durante los
  12 meses siguientes, cinco salidas: sin evento, solo gastrostomía, solo VNI, ambos o muerte.
  Usa las covariables de esa visita y da la incidencia acumulada a 3, 6 y 12 meses y
  P(respiración antes o a la vez) = P(solo VNI) + P(ambos).
- **Modelo mensual (persona-mes).** Solo sirve de comparación: muestra que, si se congelan las
  covariables, el riesgo a 6-12 meses sale infraestimado.

Las decisiones metodológicas están en `../AGENT_CONTEXT.md`, que manda sobre este archivo.

## Requisitos
- Datos de PRO-ACT en `../Datasets/2026_07_28_PROACT_ALL_FORMS/` respecto a la raíz del repo
  (fuera del repo; nunca se copian dentro). Se puede usar otra ruta con la variable de entorno
  `PROACT_DATA_DIR`.
- Python 3 con pandas, numpy, pyarrow, statsmodels, scikit-learn, lifelines y matplotlib
  (entorno `.venv` en la raíz del repo).
- Las rutas se calculan desde la ubicación de cada script, así que se puede ejecutar desde
  cualquier directorio.

## Orden de ejecución
Desde la raíz del repo:
```bash
.venv/bin/python modelo_DAVID_CLAUDE_OPUS/src/01_preparar_datos.py              # ~2 s
.venv/bin/python modelo_DAVID_CLAUDE_OPUS/src/02_tabla_persona_mes.py           # ~1 s (comparación)
.venv/bin/python modelo_DAVID_CLAUDE_OPUS/src/02_tabla_landmarks.py             # ~1 s
.venv/bin/python modelo_DAVID_CLAUDE_OPUS/src/03_modelo_multinomial.py          # ~4 s (comparación)
.venv/bin/python modelo_DAVID_CLAUDE_OPUS/src/03_modelo_landmark.py             # ~60 s (PRINCIPAL)
.venv/bin/python modelo_DAVID_CLAUDE_OPUS/src/04_sensibilidad_ventana_muerte.py # ~25 s
.venv/bin/python modelo_DAVID_CLAUDE_OPUS/src/05_robustez.py                    # ~40 s
.venv/bin/python modelo_DAVID_CLAUDE_OPUS/src/06_utilidad_clinica.py            # ~3 s
.venv/bin/python modelo_DAVID_CLAUDE_OPUS/src/07_voz_features.py               # ~30 s (VOC-ALS)
.venv/bin/python modelo_DAVID_CLAUDE_OPUS/src/08_voz_modelo.py                 # ~15 s
.venv/bin/python modelo_DAVID_CLAUDE_OPUS/src/09_voz_degradacion.py            # ~45 s
```
07-09 necesitan VOC-ALS en `../Datasets/07Dic2026_Synapse_VOC-ALS_bitsxLaMarató2026/` (o
`VOC_ALS_DIR`), parselmouth y openpyxl. **Condiciones de VOC-ALS:** uso no comercial, sin
redistribuir datos ni copias procesadas; citar Dubbioso et al., *Scientific Data* 2024;11:800.
03_modelo_landmark necesita las dos tablas de 02, porque reajusta el modelo mensual en cada fold
para compararlo (importa el código de 03_modelo_multinomial). 04 necesita
`results/modelo_coeficientes.json`, que genera 03_modelo_landmark, para saber la forma del
horizonte. `00_espaciado_visitas.py` es solo
exploratorio: imprime cada cuánto hay visitas en cada tabla.

## Qué genera cada script
`data/processed/` no se sube a git; `results/` y `docs/` sí, porque solo contienen agregados.

| Script | Genera |
|---|---|
| `01_preparar_datos.py` | `data/processed/visitas.parquet` (una fila por paciente y visita ALSFRS, con capacidad vital, peso, ΔFS, pendientes e indicadores de ausente), `data/processed/eventos.parquet` (primer evento por paciente y exclusiones), `docs/flujo_pacientes.md` (TRIPOD), `docs/validacion_etiqueta_gastrostomia.md` |
| `02_tabla_persona_mes.py` | `data/processed/persona_mes.parquet` (modelo mensual) |
| `02_tabla_landmarks.py` | `data/processed/landmarks.parquet` (landmark × mes 1-12), `docs/comprobaciones_etiquetas.md`, `results/histograma_dias_ultima_visita_muerte.png` |
| `03_modelo_multinomial.py` | `results/*_modelo_mensual.*`, `results/modelo_coeficientes_mensual.json`, `results/calibracion_modelo_mensual_test_*.png`, `data/processed/predicciones_test.parquet` |
| `03_modelo_landmark.py` | `results/metricas.md` (tabla principal y comparación), `results/odds_ratios.csv/.png`, `results/modelo_coeficientes.json` (para la app: solo coeficientes, medianas y codificación), `results/calibracion_landmark_{primera,todas}.png`, `results/calibracion_modelo_mensual.png`, `data/processed/predicciones_cv.parquet` |
| `04_sensibilidad_ventana_muerte.py` | `results/sensibilidad_ventana_muerte.md` (también se incluye en `results/metricas.md`) |
| `05_robustez.py` | `results/robustez.md` (A: sensibilidad solo gastrostomía con todos los pacientes; B: comparación con Lizio 2026 AF-PM; C: subgrupos; conclusión en lenguaje sencillo), `results/odds_ratios_sensibilidad.csv`, `results/robustez_{or_sensibilidad,lizio_calibracion,subgrupos}.png` |
| `06_utilidad_clinica.py` | `results/utilidad.md` (curvas de decisión con beneficio neto por Aalen-Johansen, tablas "por cada 100 pacientes", conclusión y aviso de la app), `results/utilidad_curva_decision.png` |
| `07_voz_features.py` | `data/processed/voz_features.parquet` (por persona, fuera de git), `results/voz_concordancia.csv` (agregado) |
| `08_voz_modelo.py` | `data/processed/voz_residuos_cv.parquet` y `data/processed/modelo_voz.json` (fuera de git; **no publicar** hasta confirmar licencia), `results/voz_metricas_modelo.json`, `results/voz_real_vs_predicho.png` |
| `09_voz_degradacion.py` | `results/voz.md` (resultados de 07-09, conclusión, limitaciones y cita), `results/voz_degradacion.png` |

`docs/prompt/` guarda las instrucciones con las que se generó el código.

## Resumen de resultados
**Muestra principal** (pacientes con ALSFRS-R): 5.152 pacientes, 48.672 visitas y 37.190
landmarks. Primer evento: 589 solo gastrostomía, 1.132 solo VNI, 157 ambos, 145 muertes y
3.129 censurados.

**Validación de la etiqueta de gastrostomía.** Se compara con "Gastrostomy tube insertion" de
eventos adversos en 219 pacientes. La regla del ALSFRS detecta el 84,5 % (94,2 % si el paciente
tiene alguna visita posterior), con un retraso mediano de 20 días.

**Rendimiento.** Validación cruzada de 5 folds por paciente, predicción desde la primera visita,
horizonte de 12 meses:

| Causa | AUC [IC 95 %] | Predicho / observado (modelo landmark) | Predicho (modelo mensual) |
|---|---|---|---|
| Solo gastrostomía | 0,824 [0,803–0,843] | 12,6 % / 12,4 % | 5,7 % |
| Solo VNI | 0,705 [0,684–0,722] | 24,7 % / 24,1 % | 16,4 % |
| Ambos | 0,704 [0,663–0,742] | 3,3 % / 3,4 % | 3,1 % |
| Muerte | 0,742 [0,701–0,783] | 3,1 % / 2,8 % | 1,0 % |
| Respiración antes o a la vez | 0,712 [0,691–0,732] | 28,0 % / 27,4 % | 19,5 % |

Los dos modelos discriminan igual, pero solo el landmark está bien calibrado. Las cifras a
6 meses y con todas las visitas como punto de predicción están en `results/metricas.md`.

**Asociaciones principales.** Odds ratios por mes, con errores estándar agrupados por paciente:
- **Gastrostomía primero:** OR 0,68 por cada punto más de bulbar; 1,37 por cada 5 % de pérdida
  de peso.
- **VNI primero:** OR 0,73 por cada punto más de respiratoria; 0,79 por cada 10 % más de
  capacidad vital; 1,45 por cada 0,5 puntos/mes más de ΔFS; 1,09 por cada punto más de bulbar
  (con la bulbar conservada, lo primero suele ser la VNI).
- **Muerte sin evento previo:** OR 1,84 por cada 10 años más de edad. El inicio bulbar tiene un
  OR de 0,36, pero es un efecto de riesgos competitivos (estos pacientes reciben antes la
  gastrostomía), no una protección.

**Sensibilidad de la ventana de muerte** (30, 60 o 90 días tras la última visita).
Gastrostomía y VNI cambian como mucho 1,3 puntos, así que se mantienen 30 días. La muerte como
primer evento a 12 meses pasa del 2,8 % al 5,6 % con 90 días, de modo que con 30 días es una
estimación baja.

**Limitaciones.**
- Gastrostomía y VNI son tratamientos recibidos, no necesidad clínica.
- El evento se fecha en la visita en que se detecta.
- El mes de la censura se observa solo en parte.
- Solo hay validación interna; falta la externa en ASSESS ALL ALS.

## App (Streamlit)
App de apoyo a la decisión compartida con dos perfiles (Neurólogo / Paciente y familia) y una
pestaña "Sobre el modelo". Solo usa `results/modelo_coeficientes.json` y resultados agregados de
`results/` y `docs/`; nunca datos de pacientes ni `data/processed/`. Lo introducido vive solo en la
sesión (no se guarda ni se envía; estadísticas de uso de Streamlit desactivadas). Los pacientes de
ejemplo son inventados. El análisis de voz no entra en el cálculo.

```bash
.venv/bin/pip install streamlit plotly        # una vez
cd modelo_DAVID_CLAUDE_OPUS && ../.venv/bin/streamlit run app/app.py
```
Se abre en http://localhost:8501 (también desde el móvil en la misma red, con la "Network URL" que
muestra Streamlit). Arrancando desde `modelo_DAVID_CLAUDE_OPUS/` se aplica el tema de
`.streamlit/config.toml`; desde otro directorio la app funciona igual (rutas relativas a
`app/`), aunque Streamlit no lee ese archivo de tema.

- `app/motor.py`: cálculo del modelo landmark a partir del JSON (sin Streamlit).
- `app/app.py`: interfaz.
- `tests/test_app.py`: comprueba que el motor reproduce exactamente `src/03_modelo_landmark.py`
  (85 landmarks reales y 7 vectores sintéticos, diferencia < 1e-9) y las pendientes de `01`.
  Ejecutar: `.venv/bin/python modelo_DAVID_CLAUDE_OPUS/tests/test_app.py` (necesita `data/processed/`).

## Referencias
- Lizio A, Lops J, Farè M, Pezzera S, Piras R, Sideri R, Tornabene D, Lunetta C, Diamanti L, Sansone VA, Cerri F. Development and validation of predictive models for 6-month gastrostomy timing in amyotrophic lateral sclerosis. BMJ Neurol Open. 2026;8:e001336. doi:10.1136/bmjno-2025-001336.
- Dubbioso R, Spisto M, Verde L, et al. Voice signals database of ALS patients with different
  dysarthria severity and healthy controls. Scientific Data. 2024;11:800 (VOC-ALS).


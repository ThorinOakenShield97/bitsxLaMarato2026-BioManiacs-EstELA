# Modelo Codex de Thorin

Modelo PRO-ACT para estimar la secuencia temporal de gastrostomía, VNI y muerte. Todo el código y los resultados de esta implementación viven en esta carpeta; `modelo_DAVID_CLAUDE_OPUS/` se conserva como trabajo independiente y no se modifica.

## Enfoque

- **Principal: super-landmarking.** Cada visita sin evento previo inicia un horizonte de hasta 12 meses. En una consulta nueva se actualiza la predicción con las covariables de esa visita; para cada pronóstico, esas covariables quedan congeladas durante su horizonte. La evaluación desde la primera visita se acompaña de otra usando todas las visitas.
- **Comparación:** modelo persona-mes con covariables actualizadas al entrenar, congeladas al predecir desde una visita.
- **Estimación:** se intenta `MNLogit`; ante matriz singular se usa regresión multinomial L2 (`alpha=0.1`, equivalente a `C=10`) con escalado aprendido dentro de train.
- **Evaluación:** 5 folds por paciente, predicciones fuera de fold, calibración/AUC a 6 y 12 meses, IC AUC por bootstrap de paciente y métricas IPCW como sensibilidad a censura en el landmark basal. Se compara también el AF-PM publicado para gastrostomía a 6 meses.

## Ejecución

Se requieren estos Parquet agregados en `data/processed/`:

- `visitas.parquet`
- `eventos.parquet`
- `persona_mes.parquet`

Con las dependencias del repositorio en `.venv`, ejecutar desde la raíz:

```bash
MPLCONFIGDIR=/tmp/mpl-config .venv/bin/python modelo_THORIN_CODEX/src/02_tabla_landmarks.py
MPLCONFIGDIR=/tmp/mpl-config .venv/bin/python modelo_THORIN_CODEX/src/03_modelo_landmark.py
MPLCONFIGDIR=/tmp/mpl-config .venv/bin/python modelo_THORIN_CODEX/src/04_sensibilidad_ventana_muerte.py
```

Los Parquet de pacientes quedan bajo `data/processed/`, ignorado por Git. Los resultados agregados se guardan en `results/`.

## Resultados actuales

- 37.190 landmarks en 5.152 pacientes.
- El horizonte cuadrático se eligió por calibración CV (error medio 1,45 pp frente a 1,56 pp con tramos); AUC medio de primera visita 0,755.
- A 12 meses, para VNI sin gastrostomía, el modelo super-landmark predice 24,7 % frente a 24,1 % observado; el modelo mensual congelado predice 16,6 % frente a 24,1 % observado. La principal diferencia es calibración, no discriminación.
- Baseline AF-PM de Lizio, en 1.183 landmarks con FVC (no SVC): AUC 0,799 y Brier 0,081 en las 989 personas con estado conocido a 6 meses; el super-landmark OOF en los mismos casos logra AUC 0,801 y Brier 0,057. En la cohorte completa con predictores, el baseline predice 15,2 % frente a 5,9 % de incidencia AJ. Es una comparación exploratoria por diferencias de cohorte y etiqueta.
- La sensibilidad a la ventana de muerte conserva 30 días como principal para gastro/VNI; la muerte observada a 12 meses varía de 2,8 % (30 días) a 5,6 % (90 días).

Detalles y límites en `results/metricas.md`, `results/sensibilidad_ventana_muerte.md` y `docs/NOTAS.md`.

## Límites

Las etiquetas de PRO-ACT son tratamientos recibidos, no medidas directas de cuándo eran clínicamente necesarios; el modelo estima tratamientos observados en esa cohorte, con sus prácticas clínicas y retrasos de registro. La discriminación de VNI y respiración es moderada (AUC alrededor de 0,70), así que las probabilidades describen incertidumbre y no son recomendaciones automáticas. Falta validación externa. El AF-PM se evalúa con una etiqueta PRO-ACT de primer evento y solo en registros con FVC (no SVC), por lo que no equivale a validar su desenlace original. No se simula aún la degradación por error de voz: el workbook VOC-ALS no contiene una predicción validada de subescala bulbar ni una correspondencia legible de encabezados que permita estimar ese error sin desarrollar y validar antes un modelo de voz independiente.

## Demo por paciente

La app de Streamlit está en `app/streamlit_app.py`. Instala sus dependencias con `pip install -r modelo_THORIN_CODEX/app/requirements.txt` y ejecútala desde la raíz con `streamlit run modelo_THORIN_CODEX/app/streamlit_app.py`. Comprueba que la persona aún no ha alcanzado los criterios de evento y muestra las incidencias acumuladas a 3, 6 y 12 meses sin guardar las entradas.

El prototipo del portal web está en `app/web/` y se sirve sin instalar dependencias con `cd modelo_THORIN_CODEX && python3 -m http.server 8000`; abre `http://localhost:8000/app/web/`. El portal usa una copia intacta de los coeficientes del modelo final del equipo en `results/modelo_final_coeficientes.json`; la carpeta fuente `modelo_FINAL/` no se modifica. Su motor JavaScript todavía necesita comparación numérica con `modelo_FINAL/app/motor.py` y no debe usarse para decisiones clínicas ni como demo validada. La ruta de implementación está en `docs/ruta_implementacion_portal_web.md`.

La comparación de los tres modelos está en `docs/comparacion_modelo_david.md`. La ruta de
validación externa y evaluación de VOC-ALS se mantiene en `AGENT_CONTEXT.md`.

La propuesta del portal web orientado a una visita compartida está en
`docs/propuesta_portal_web.md`.

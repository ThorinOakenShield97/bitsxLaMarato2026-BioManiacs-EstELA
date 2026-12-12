# Modelo Codex de Thorin

Modelo PRO-ACT para estimar la secuencia temporal de gastrostomía, VNI y muerte. Todo el código y los resultados de esta implementación viven en esta carpeta; `modelo_DAVID_CLAUDE_OPUS/` se conserva como trabajo independiente y no se modifica.

## Enfoque

- **Principal: super-landmarking.** Cada visita sin evento previo inicia un horizonte de hasta 12 meses. Las covariables se congelan en esa visita; el modelo incluye el horizonte y el tiempo desde el inicio de síntomas, no el tiempo arbitrario desde la entrada al ensayo.
- **Comparación:** modelo persona-mes con covariables actualizadas al entrenar, congeladas al predecir desde una visita.
- **Estimación:** se intenta `MNLogit`; ante matriz singular se usa regresión multinomial L2 (`alpha=0.1`, equivalente a `C=10`) con escalado aprendido dentro de train.
- **Evaluación:** 5 folds por paciente, predicciones fuera de fold, calibración/AUC a 6 y 12 meses, IC AUC por bootstrap de paciente. Se compara también el AF-PM publicado para gastrostomía a 6 meses.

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
- Baseline AF-PM de Lizio, solo en 989 landmarks con FVC (no SVC): AUC 0,799 y Brier 0,081; el super-landmark en los mismos casos logra AUC 0,801 y Brier 0,057. El baseline predice 15,5 % frente a 6,4 % de incidencia AJ, señal de mala calibración en esta cohorte/etiqueta distinta.
- La sensibilidad a la ventana de muerte conserva 30 días como principal para gastro/VNI; la muerte observada a 12 meses varía de 2,8 % (30 días) a 5,6 % (90 días).

Detalles y límites en `results/metricas.md`, `results/sensibilidad_ventana_muerte.md` y `docs/NOTAS.md`.

## Límites

Las etiquetas de PRO-ACT son tratamientos recibidos, no necesidad clínica. El AF-PM externo se evalúa con una etiqueta PRO-ACT de primer evento y solo en registros con FVC (no SVC), por lo que la comparación no equivale a una validación de su desenlace original. No se simula aún la degradación por error de voz: el workbook VOC-ALS no contiene una predicción validada de subescala bulbar ni una correspondencia legible de encabezados que permita estimar ese error sin desarrollar y validar antes un modelo de voz independiente.

## Demo por paciente

La app de Streamlit está en `app/streamlit_app.py`. Instala sus dependencias con `pip install -r modelo_THORIN_CODEX/app/requirements.txt` y ejecútala desde la raíz con `streamlit run modelo_THORIN_CODEX/app/streamlit_app.py`. Comprueba que la persona aún no ha alcanzado los criterios de evento y muestra las incidencias acumuladas a 3, 6 y 12 meses sin guardar las entradas.

La comparación de métricas con el modelo de David está en `docs/comparacion_modelo_david.md`.

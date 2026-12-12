# Modelo Codex de Thorin

Implementación del modelo multinomial persona-mes para el reto ELA. Esta carpeta contiene el trabajo de Codex/Thorin; el modelo y los resultados de David permanecen en `modelo_DAVID_CLAUDE_OPUS/` sin cambios.

## Ejecución

El script espera estos archivos agregados en `data/processed/`:

- `persona_mes.parquet`
- `visitas.parquet`
- `eventos.parquet`

No se incluyen datos de pacientes en Git. Con las dependencias del proyecto instaladas en `.venv`, ejecutar desde la raíz del repositorio:

```bash
MPLCONFIGDIR=/tmp/mpl-config .venv/bin/python modelo_THORIN_CODEX/src/03_modelo_multinomial.py
```

El modelo intenta primero `MNLogit`; si no converge, usa regresión logística multinomial con regularización L2 (`alpha=0.1`, equivalente a `C=10`). Los resultados se guardan en `results/`. En el ajuste regularizado las OR son puntuales y no se estiman intervalos de confianza ni valores p.

## Resultados actuales

Evaluación en test separada por paciente (semilla 42): 4.122 pacientes de entrenamiento y 1.030 de test. Las AUC a 6 y 12 meses están en `results/metricas_modelo_mensual.md`; ninguna supera 0,95. La calibración y las OR se muestran en los archivos asociados de `results/`.

Las etiquetas son tratamientos registrados (gastrostomía y VNI), no necesidad clínica; el modelo es exploratorio y no está validado para decisiones asistenciales.

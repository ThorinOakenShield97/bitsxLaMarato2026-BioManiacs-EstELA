# Benchmark binario tipo Lizio AF-PM en PRO-ACT

Modelo paralelo de regresión logística: edad, subescala bulbar y FVC% disponible en la primera visita; objetivo = primera detección PRO-ACT de gastrostomía en 6 meses.

## Cohorte y partición

Pacientes elegibles: 5,152; train: 3,434; test: 1,718 (semilla 42).
Train con desenlace conocido: 2,770, casos 251. Test con desenlace conocido: 1,384, casos 131; censurados antes de 6 meses: 334.
FVC disponible en primera visita de test: 538/1,718. El archivo PRO-ACT no permite confirmar que las mediciones sean sentadas como en Lizio.

Los casos son gastrostomía por Q3 ≤ 1 o Q5b informado detectada en visita dentro de 182,64 días. Un evento después de 6 meses, muerte antes de 6 meses o seguimiento hasta 6 meses sin evento son controles. Censurados sin evento antes de 6 meses se excluyen. La fecha es de detección por ALSFRS-R, no necesariamente la fecha real de colocación.

## Discriminación y calibración

- ROC AUC temporal IPCW: **0.833** (IC95% bootstrap por paciente 0.792–0.871); complete-case sin ponderar: 0.833.
- Brier IPCW: **0.0628**; Brier complete-case descriptivo: 0.0693.
- Riesgo medio predicho: 0.090; incidencia ponderada IPCW observada: 0.083.

## Clasificación

Umbral Youden elegido solo en submuestra de entrenamiento (n=555, casos=37): **0.085**. No se usó el umbral publicado por Lizio.
En test: precisión IPCW 0.240; sensibilidad 0.786; especificidad 0.774; F1 IPCW **0.367** (IC95% bootstrap 0.315–0.420).

Matriz cruda (filas = observado, columnas = predicho; [negativo, positivo]):

| Observado \ Predicho | No PEG ≤6m | PEG ≤6m |
|---|---:|---:|
| No PEG ≤6m | 969 | 284 |
| PEG ≤6m | 28 | 103 |

Matriz ponderada IPCW (los valores pueden ser decimales):

| Observado \ Predicho | No PEG ≤6m | PEG ≤6m |
|---|---:|---:|
| No PEG ≤6m | 1213.2 | 355.1 |
| PEG ≤6m | 30.5 | 111.9 |

## Comparabilidad y límites

Es un benchmark, no una réplica exacta: el desenlace PRO-ACT es un proxy clínico basado en ALSFRS-R y su fecha puede retrasar la colocación; la postura de FVC no es verificable; PRO-ACT procede de ensayos y Lizio de centros clínicos. Por tanto, las métricas no se comparan como si fueran una validación externa directa. La partición ya fue usada para el análisis principal; este benchmark es exploratorio y una confirmación requerirá test nuevo no examinado o cohorte externa.

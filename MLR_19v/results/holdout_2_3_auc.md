# Holdout por paciente: entrenamiento 2/3, validación 1/3

Semilla: 42. Pacientes: 5,152 (train 3,434; test 1,718).
El modelo se ajusta con los landmarks de los pacientes de entrenamiento. La evaluación usa únicamente la primera visita de cada paciente reservado para test.

Casos: evento objetivo antes o en el horizonte. Controles: otro evento competitivo antes/en el horizonte o seguimiento sin evento hasta el horizonte. Se excluyen censurados antes del horizonte.
AUC con IC95% percentil por bootstrap de pacientes (1.000 réplicas). Es una sola partición aleatoria: la estimación depende de la semilla y no sustituye validación externa.

| Horizonte | Desenlace | N evaluable | Casos | Controles | ROC AUC (IC95%) |
|---:|---|---:|---:|---:|---:|
| 6 meses | solo_gastrostomia | 1,455 | 103 | 1,352 | 0.846 (0.798–0.885) |
| 6 meses | solo_vni | 1,455 | 179 | 1,276 | 0.701 (0.658–0.742) |
| 6 meses | ambos | 1,455 | 16 | 1,439 | 0.782 (0.664–0.874) |
| 6 meses | muerte | 1,455 | 19 | 1,436 | 0.725 (0.618–0.824) |
| 6 meses | respiracion_antes_o_a_la_vez | 1,455 | 195 | 1,260 | 0.705 (0.664–0.743) |
| 12 meses | solo_gastrostomia | 1,079 | 178 | 901 | 0.843 (0.812–0.873) |
| 12 meses | solo_vni | 1,079 | 318 | 761 | 0.709 (0.675–0.741) |
| 12 meses | ambos | 1,079 | 36 | 1,043 | 0.679 (0.601–0.757) |
| 12 meses | muerte | 1,079 | 37 | 1,042 | 0.713 (0.642–0.788) |
| 12 meses | respiracion_antes_o_a_la_vez | 1,079 | 354 | 725 | 0.713 (0.680–0.745) |

## Calibración

Observado por Aalen–Johansen, considerando los riesgos competitivos; ICI = error absoluto medio entre deciles.

| Horizonte | Desenlace | Riesgo medio predicho | Incidencia observada | ICI |
|---:|---|---:|---:|---:|
| 6 meses | solo_gastrostomia | 0.058 | 0.059 | 0.014 |
| 6 meses | solo_vni | 0.123 | 0.098 | 0.031 |
| 6 meses | ambos | 0.017 | 0.010 | 0.008 |
| 6 meses | muerte | 0.012 | 0.012 | 0.007 |
| 6 meses | respiracion_antes_o_a_la_vez | 0.140 | 0.108 | 0.031 |
| 12 meses | solo_gastrostomia | 0.125 | 0.129 | 0.028 |
| 12 meses | solo_vni | 0.252 | 0.229 | 0.039 |
| 12 meses | ambos | 0.037 | 0.027 | 0.019 |
| 12 meses | muerte | 0.030 | 0.027 | 0.010 |
| 12 meses | respiracion_antes_o_a_la_vez | 0.289 | 0.256 | 0.032 |

## Brier con IPCW

Menor es mejor; el peso de censura se estima solo en entrenamiento.

| Horizonte | Desenlace | Brier IPCW |
|---:|---|---:|
| 6 meses | solo_gastrostomia | 0.0489 |
| 6 meses | solo_vni | 0.0931 |
| 6 meses | ambos | 0.0101 |
| 6 meses | muerte | 0.0115 |
| 6 meses | respiracion_antes_o_a_la_vez | 0.1006 |
| 12 meses | solo_gastrostomia | 0.0891 |
| 12 meses | solo_vni | 0.1655 |
| 12 meses | ambos | 0.0262 |
| 12 meses | muerte | 0.0269 |
| 12 meses | respiracion_antes_o_a_la_vez | 0.1766 |

## Clasificación: matriz de confusión y F1

Regla fijada antes de abrir el test: asignar la clase con mayor probabilidad entre supervivencia sin evento y las cuatro CIF. Las matrices muestran conteos IPCW (pueden ser decimales). La fila es la clase observada y la columna la predicha. Se excluyen de estas métricas los censurados antes de H; los IC95% se obtienen por bootstrap de pacientes.

### 6 meses

Clasificables: 1,455/1,718; censurados antes del horizonte: 263. Macro-F1 eventos: 0.115 (IC95% 0.069–0.167).

| Clase | Precisión IPCW | Sensibilidad IPCW | F1 IPCW (IC95%) | Soporte IPCW |
|---|---:|---:|---:|---:|
| sin_evento | 0.826 | 0.980 | 0.896 (0.884–0.908) | 1432.6 |
| solo_gastrostomia | 0.452 | 0.160 | 0.236 (0.147–0.329) | 109.7 |
| solo_vni | 0.494 | 0.075 | 0.130 (0.074–0.189) | 191.2 |
| ambos | 0.000 | 0.000 | 0.000 (0.000–0.000) | 16.8 |
| muerte | 1.000 | 0.050 | 0.094 (0.000–0.285) | 20.4 |

| Observada \ Predicha | sin_evento | solo_gastrostomia | solo_vni | ambos | muerte |
|---|---:|---:|---:|---:|---:|
| sin_evento | 1403.7 | 15.1 | 11.3 | 2.5 | 0.0 |
| solo_gastrostomia | 89.9 | 17.5 | 2.3 | 0.0 | 0.0 |
| solo_vni | 174.9 | 2.0 | 14.3 | 0.0 | 0.0 |
| ambos | 14.7 | 2.1 | 0.0 | 0.0 | 0.0 |
| muerte | 16.3 | 2.0 | 1.1 | 0.0 | 1.0 |

### 12 meses

Clasificables: 1,079/1,718; censurados antes del horizonte: 639. Macro-F1 eventos: 0.188 (IC95% 0.159–0.219).

| Clase | Precisión IPCW | Sensibilidad IPCW | F1 IPCW (IC95%) | Soporte IPCW |
|---|---:|---:|---:|---:|
| sin_evento | 0.707 | 0.922 | 0.800 (0.778–0.822) | 1176.6 |
| solo_gastrostomia | 0.496 | 0.336 | 0.401 (0.326–0.467) | 221.5 |
| solo_vni | 0.464 | 0.233 | 0.310 (0.258–0.364) | 396.6 |
| ambos | 0.000 | 0.000 | 0.000 (0.000–0.000) | 44.7 |
| muerte | 0.419 | 0.021 | 0.040 (0.000–0.134) | 48.0 |

| Observada \ Predicha | sin_evento | solo_gastrostomia | solo_vni | ambos | muerte |
|---|---:|---:|---:|---:|---:|
| sin_evento | 1084.3 | 41.5 | 50.8 | 0.0 | 0.0 |
| solo_gastrostomia | 109.7 | 74.5 | 36.1 | 1.3 | 0.0 |
| solo_vni | 280.0 | 21.6 | 92.3 | 1.3 | 1.4 |
| ambos | 28.0 | 7.8 | 8.8 | 0.0 | 0.0 |
| muerte | 31.4 | 4.8 | 10.8 | 0.0 | 1.0 |

## Interpretación y límites

Este análisis evalúa discriminación, calibración y clasificación en un único tercio reservado; no demuestra generalización a otros hospitales. AUC y calibración evalúan propiedades distintas. F1 depende de la regla argmax fijada aquí y no representa una recomendación clínica. Los censurados antes del horizonte no se etiquetan como ‘sin evento’; se excluyen de clasificación y reciben peso cero en Brier.

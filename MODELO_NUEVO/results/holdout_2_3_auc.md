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

## Interpretación

Este resultado estima discriminación en el tercio reservado de pacientes. No demuestra por sí solo calibración ni generalización a otros hospitales. Los pacientes censurados antes del horizonte no entran en el AUC; por eso hay que informar los tamaños de casos, controles y evaluables junto con cada cifra.

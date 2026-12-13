# Validación interna-externa en PRO-ACT (dejar un grupo fuera)

Generado por `src/12_validacion_interna_externa.py`. PRO-ACT no identifica el ensayo de origen; los grupos lo aproximan con una regla **fijada antes de ver resultados**:

- **Principal:** formulario de capacidad vital (solo_FVC/solo_SVC/ambos/sin_CV) × calendario (mensual si mediana entre visitas <= 45 días); grupos con < 300 pacientes o < 20 eventos a 12 m de alguna causa -> 'otros'.
- **Secundario:** versión del ALSFRS: solo_R / R_y_original.

Para cada grupo se reentrena el modelo final con el resto (medianas, indicadores y coeficientes aprendidos sin el grupo) y se evalúa en la primera visita del grupo excluido. AUC con IC 95 % por bootstrap de pacientes; predicho / observado con Aalen-Johansen; error de calibración por deciles. Metaanálisis de efectos aleatorios (DerSimonian-Laird sobre logit del AUC) con I² e intervalo de predicción del 95 %.

## Partición principal

Grupos (pacientes): ambos·espaciado 318, otros 316, solo_FVC·espaciado 872, solo_FVC·mensual 1,013, solo_SVC·mensual 2,633

| Grupo excluido | H | Desenlace | n | Casos | AUC [IC 95 %] | Predicho / observado | Dif. (pp) | Error calib. |
|---|---|---|---|---|---|---|---|---|
| ambos·espaciado | 6 m | solo gastrostomía | 318 | 16 | 0.747 [0.589–0.871] | 7.7 / 4.8 % | +2.9 | 4.9 pp |
| ambos·espaciado | 6 m | solo VNI | 318 | 23 | 0.714 [0.588–0.828] | 14.2 / 6.5 % | +7.7 | 7.4 pp |
| ambos·espaciado | 6 m | respiración antes o a la vez | 318 | 27 | 0.721 [0.598–0.816] | 15.8 / 7.7 % | +8.1 | 9.0 pp |
| ambos·espaciado | 12 m | solo gastrostomía | 318 | 39 | 0.801 [0.717–0.872] | 15.9 / 13.9 % | +2.0 | 5.0 pp |
| ambos·espaciado | 12 m | solo VNI | 318 | 54 | 0.681 [0.609–0.751] | 28.4 / 18.9 % | +9.5 | 9.7 pp |
| ambos·espaciado | 12 m | respiración antes o a la vez | 318 | 62 | 0.665 [0.583–0.737] | 31.7 / 21.7 % | +10.0 | 9.5 pp |
| otros | 6 m | solo gastrostomía | 316 | 23 | 0.815 [0.709–0.896] | 5.9 / 7.4 % | -1.5 | 3.6 pp |
| otros | 6 m | solo VNI | 316 | 46 | 0.671 [0.573–0.767] | 8.5 / 13.3 % | -4.9 | 7.4 pp |
| otros | 6 m | respiración antes o a la vez | 316 | 53 | 0.660 [0.564–0.737] | 9.5 / 15.9 % | -6.4 | 6.4 pp |
| otros | 12 m | solo gastrostomía | 316 | 33 | 0.799 [0.696–0.877] | 13.0 / 16.6 % | -3.6 | 7.2 pp |
| otros | 12 m | solo VNI | 316 | 65 | 0.744 [0.668–0.818] | 18.1 / 32.4 % | -14.3 | 20.8 pp |
| otros | 12 m | respiración antes o a la vez | 316 | 74 | 0.705 [0.603–0.788] | 20.4 / 36.3 % | -15.9 | 19.5 pp |
| solo_FVC·espaciado | 6 m | solo gastrostomía | 872 | 48 | 0.843 [0.782–0.906] | 9.7 / 5.1 % | +4.6 | 4.2 pp |
| solo_FVC·espaciado | 6 m | solo VNI | 872 | 98 | 0.695 [0.648–0.755] | 12.2 / 10.7 % | +1.5 | 1.9 pp |
| solo_FVC·espaciado | 6 m | respiración antes o a la vez | 872 | 115 | 0.723 [0.678–0.773] | 12.7 / 12.6 % | +0.0 | 1.2 pp |
| solo_FVC·espaciado | 12 m | solo gastrostomía | 872 | 105 | 0.799 [0.747–0.850] | 19.5 / 13.0 % | +6.6 | 6.7 pp |
| solo_FVC·espaciado | 12 m | solo VNI | 872 | 216 | 0.720 [0.683–0.762] | 23.7 / 27.6 % | -3.9 | 4.4 pp |
| solo_FVC·espaciado | 12 m | respiración antes o a la vez | 872 | 246 | 0.750 [0.710–0.788] | 24.8 / 31.1 % | -6.3 | 8.1 pp |
| solo_FVC·mensual | 6 m | solo gastrostomía | 1,013 | 54 | 0.839 [0.766–0.898] | 5.6 / 4.9 % | +0.7 | 2.1 pp |
| solo_FVC·mensual | 6 m | solo VNI | 1,013 | 78 | 0.705 [0.627–0.778] | 12.5 / 7.1 % | +5.4 | 5.0 pp |
| solo_FVC·mensual | 6 m | respiración antes o a la vez | 1,013 | 88 | 0.692 [0.624–0.760] | 14.2 / 8.1 % | +6.1 | 5.8 pp |
| solo_FVC·mensual | 12 m | solo gastrostomía | 1,013 | 106 | 0.810 [0.756–0.858] | 12.0 / 13.3 % | -1.3 | 3.4 pp |
| solo_FVC·mensual | 12 m | solo VNI | 1,013 | 137 | 0.706 [0.659–0.758] | 25.6 / 18.1 % | +7.6 | 8.1 pp |
| solo_FVC·mensual | 12 m | respiración antes o a la vez | 1,013 | 155 | 0.683 [0.630–0.725] | 29.1 / 20.4 % | +8.7 | 9.7 pp |
| solo_SVC·mensual | 6 m | solo gastrostomía | 2,633 | 131 | 0.829 [0.791–0.866] | 3.3 / 4.8 % | -1.5 | 2.0 pp |
| solo_SVC·mensual | 6 m | solo VNI | 2,633 | 321 | 0.676 [0.644–0.710] | 19.8 / 11.9 % | +7.9 | 7.8 pp |
| solo_SVC·mensual | 6 m | respiración antes o a la vez | 2,633 | 351 | 0.688 [0.659–0.717] | 22.8 / 12.9 % | +9.9 | 9.9 pp |
| solo_SVC·mensual | 12 m | solo gastrostomía | 2,633 | 230 | 0.797 [0.764–0.823] | 7.2 / 11.1 % | -3.9 | 4.0 pp |
| solo_SVC·mensual | 12 m | solo VNI | 2,633 | 517 | 0.675 [0.647–0.706] | 37.4 / 25.1 % | +12.2 | 12.3 pp |
| solo_SVC·mensual | 12 m | respiración antes o a la vez | 2,633 | 586 | 0.683 [0.654–0.710] | 42.9 / 28.8 % | +14.2 | 14.0 pp |

**Heterogeneidad del AUC (efectos aleatorios):**

| Desenlace | Grupos | Rango AUC | AUC combinado [IC 95 %] | Intervalo de predicción 95 % | I² |
|---|---|---|---|---|---|
| solo gastrostomía 6m | 5 | 0.747–0.843 | 0.827 [0.797–0.852] | 0.777–0.867 | 0 % |
| solo VNI 6m | 5 | 0.671–0.714 | 0.684 [0.658–0.709] | 0.642–0.724 | 0 % |
| respiración antes o a la vez 6m | 5 | 0.660–0.723 | 0.695 [0.672–0.717] | 0.657–0.730 | 0 % |
| solo gastrostomía 12m | 5 | 0.797–0.810 | 0.800 [0.778–0.821] | 0.763–0.833 | 0 % |
| solo VNI 12m | 5 | 0.675–0.744 | 0.697 [0.673–0.720] | 0.641–0.747 | 18 % |
| respiración antes o a la vez 12m | 5 | 0.665–0.750 | 0.699 [0.666–0.730] | 0.596–0.785 | 51 % |

## Partición secundario

Grupos (pacientes): R_y_original 978, solo_R 4,174

| Grupo excluido | H | Desenlace | n | Casos | AUC [IC 95 %] | Predicho / observado | Dif. (pp) | Error calib. |
|---|---|---|---|---|---|---|---|---|
| R_y_original | 6 m | solo gastrostomía | 978 | 51 | 0.795 [0.726–0.875] | 4.1 / 5.4 % | -1.3 | 1.1 pp |
| R_y_original | 6 m | solo VNI | 978 | 78 | 0.713 [0.657–0.770] | 13.6 / 7.8 % | +5.9 | 5.9 pp |
| R_y_original | 6 m | respiración antes o a la vez | 978 | 91 | 0.712 [0.657–0.771] | 14.7 / 8.9 % | +5.9 | 6.0 pp |
| R_y_original | 12 m | solo gastrostomía | 978 | 106 | 0.791 [0.736–0.837] | 9.2 / 13.2 % | -4.0 | 4.4 pp |
| R_y_original | 12 m | solo VNI | 978 | 172 | 0.691 [0.646–0.736] | 27.8 / 21.6 % | +6.2 | 5.9 pp |
| R_y_original | 12 m | respiración antes o a la vez | 978 | 196 | 0.688 [0.639–0.734] | 30.3 / 24.6 % | +5.7 | 6.5 pp |
| solo_R | 6 m | solo gastrostomía | 4,174 | 221 | 0.855 [0.828–0.877] | 6.2 / 5.2 % | +1.0 | 1.4 pp |
| solo_R | 6 m | solo VNI | 4,174 | 488 | 0.650 [0.622–0.676] | 12.8 / 11.0 % | +1.8 | 3.2 pp |
| solo_R | 6 m | respiración antes o a la vez | 4,174 | 543 | 0.658 [0.633–0.682] | 14.9 / 12.2 % | +2.7 | 3.3 pp |
| solo_R | 12 m | solo gastrostomía | 4,174 | 407 | 0.828 [0.807–0.849] | 14.6 / 12.5 % | +2.1 | 2.6 pp |
| solo_R | 12 m | solo VNI | 4,174 | 817 | 0.648 [0.628–0.668] | 27.5 / 24.6 % | +3.0 | 7.1 pp |
| solo_R | 12 m | respiración antes o a la vez | 4,174 | 927 | 0.650 [0.627–0.671] | 31.5 / 28.1 % | +3.4 | 7.1 pp |

**Heterogeneidad del AUC (efectos aleatorios):**

| Desenlace | Grupos | Rango AUC | AUC combinado [IC 95 %] | Intervalo de predicción 95 % | I² |
|---|---|---|---|---|---|
| solo gastrostomía 6m | 2 | 0.795–0.855 | 0.836 [0.776–0.883] | — | 56 % |
| solo VNI 6m | 2 | 0.650–0.713 | 0.675 [0.611–0.734] | — | 69 % |
| respiración antes o a la vez 6m | 2 | 0.658–0.712 | 0.678 [0.624–0.727] | — | 62 % |
| solo gastrostomía 12m | 2 | 0.791–0.828 | 0.816 [0.780–0.848] | — | 47 % |
| solo VNI 12m | 2 | 0.648–0.691 | 0.664 [0.623–0.704] | — | 62 % |
| respiración antes o a la vez 12m | 2 | 0.650–0.688 | 0.663 [0.627–0.698] | — | 49 % |

## Recalibración del intercepto en el grupo excluido (partición principal)

Con `external_validation/validar.py`: un desplazamiento δ por causa sumado al intercepto, que iguala la incidencia predicha y la observada a 12 meses en el grupo. *En muestra* es optimista (δ se estima y evalúa con los mismos pacientes); *validación cruzada* estima δ en una mitad de pacientes del grupo y evalúa en la otra.

| H | Desenlace | Media |pred − obs| antes | En muestra | Validación cruzada | Máx. antes → VC | Error por grupos de riesgo antes → VC |
|---|---|---|---|---|---|---|
| 6 m | solo gastrostomía | 2.2 pp | 1.0 pp | 1.3 pp | 4.6 → 2.2 pp | 3.4 → 2.4 pp |
| 6 m | solo VNI | 5.5 pp | 2.3 pp | 2.1 pp | 7.9 → 3.6 pp | 5.9 → 3.7 pp |
| 6 m | respiración antes o a la vez | 6.1 pp | 2.3 pp | 1.9 pp | 9.9 → 2.6 pp | 6.5 → 3.7 pp |
| 12 m | solo gastrostomía | 3.5 pp | 0.0 pp | 1.4 pp | 6.6 → 5.1 pp | 5.3 → 4.0 pp |
| 12 m | solo VNI | 9.5 pp | 0.0 pp | 0.4 pp | 14.3 → 0.8 pp | 11.1 → 5.2 pp |
| 12 m | respiración antes o a la vez | 11.0 pp | 0.9 pp | 1.1 pp | 15.9 → 2.2 pp | 12.2 → 6.3 pp |

δ por grupo (sumado a β0): ambos·espaciado: gastrostomia -0.29, vni -0.54, ambos +0.00, muerte +0.00; otros: gastrostomia +0.52, vni +0.85, ambos +0.00, muerte +0.00; solo_FVC·espaciado: gastrostomia -0.50, vni +0.16, ambos +1.21, muerte +0.00; solo_FVC·mensual: gastrostomia +0.06, vni -0.42, ambos +0.00, muerte +0.12; solo_SVC·mensual: gastrostomia +0.37, vni -0.57, ambos -0.58, muerte +0.03

## Recalibración del intercepto en el grupo excluido (partición secundario)

Con `external_validation/validar.py`: un desplazamiento δ por causa sumado al intercepto, que iguala la incidencia predicha y la observada a 12 meses en el grupo. *En muestra* es optimista (δ se estima y evalúa con los mismos pacientes); *validación cruzada* estima δ en una mitad de pacientes del grupo y evalúa en la otra.

| H | Desenlace | Media |pred − obs| antes | En muestra | Validación cruzada | Máx. antes → VC | Error por grupos de riesgo antes → VC |
|---|---|---|---|---|---|---|
| 6 m | solo gastrostomía | 1.2 pp | 0.4 pp | 0.5 pp | 1.3 → 0.6 pp | 1.3 → 1.4 pp |
| 6 m | solo VNI | 3.8 pp | 1.5 pp | 1.5 pp | 5.9 → 3.0 pp | 4.5 → 2.9 pp |
| 6 m | respiración antes o a la vez | 4.3 pp | 1.7 pp | 1.7 pp | 5.9 → 3.0 pp | 4.6 → 2.7 pp |
| 12 m | solo gastrostomía | 3.1 pp | 0.0 pp | 0.2 pp | 4.0 → 0.3 pp | 3.5 → 2.5 pp |
| 12 m | solo VNI | 4.6 pp | 0.0 pp | 0.4 pp | 6.2 → 0.5 pp | 6.5 → 5.5 pp |
| 12 m | respiración antes o a la vez | 4.6 pp | 0.0 pp | 0.1 pp | 5.7 → 0.1 pp | 6.8 → 5.1 pp |

δ por grupo (sumado a β0): R_y_original: gastrostomia +0.41, vni -0.26, ambos +0.20, muerte +0.68; solo_R: gastrostomia -0.30, vni -0.22, ambos -0.24, muerte -0.73

## Conclusión (en lenguaje sencillo)

- **La capacidad de ordenar a los pacientes se mantiene al cambiar de grupo.** A 12 meses, el AUC de gastrostomía va de 0.80 a 0.81 (combinado 0.80, I² 0 %) y el de VNI de 0.68 a 0.74 (combinado 0.70); algo por debajo de la CV habitual (0,82 y 0,71), como es esperable al evaluar fuera del grupo de entrenamiento.
- **La cifra absoluta no se mantiene tan bien.** La diferencia entre riesgo predicho y observado a 12 meses va de -4 a +7 puntos en gastrostomía y de -14 a +12 en VNI (-16 a +14 en respiración antes o a la vez), según el grupo: la frecuencia de VNI depende mucho del origen de los pacientes (práctica clínica, calendario de visitas). En un centro nuevo conviene **recalibrar** (al menos el intercepto de cada causa) antes de usar las cifras absolutas; el orden de riesgo sí es transportable.
- **Recalibrar el intercepto lo corrige casi del todo.** Con un desplazamiento por causa estimado en el propio centro (validación cruzada en dos mitades), la diferencia media entre predicho y observado a 12 meses baja de 9.5 a 0.4 puntos en VNI (peor grupo 14.3 → 0.8), de 11.0 a 1.1 en respiración antes o a la vez y de 3.5 a 1.4 en gastrostomía. El error por grupos de riesgo de VNI baja de 11.1 a 5.2 puntos (el intercepto corrige el nivel, no la pendiente). El AUC apenas cambia (≤ 0.02). Necesita unos cientos de pacientes del centro con seguimiento a 12 meses y >= 20 eventos por causa.
- Cuando el grupo excluido es el de solo SVC (y, en la partición secundaria, el de solo R), MNLogit no converge con el resto y se usa el respaldo L2 (sin IC de los OR; no afecta a las predicciones).
- Los grupos aproximan orígenes, no son ensayos reales. La validación externa de verdad queda para ASSESS ALL ALS (`external_validation/`).

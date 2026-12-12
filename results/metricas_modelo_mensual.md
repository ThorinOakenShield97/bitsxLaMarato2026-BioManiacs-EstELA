# Métricas del modelo multinomial (test)

Generado por `src/03_modelo_multinomial.py`.

- Modelo: MNLogit, unidades clínicas. Riesgos competitivos en tiempo discreto (persona-mes), categoría de
  referencia = sin evento. Odds ratios en `results/odds_ratios_modelo_mensual.csv` y `results/odds_ratios_modelo_mensual.png`.
- Partición por paciente 80/20 (semilla 42): train 4,122 pacientes
  (37,390 filas); test 1,030 pacientes (9,379 filas).
- Predicción: covariables de la visita (landmark) congeladas; se encadenan las probabilidades
  mensuales avanzando el mes desde la entrada. "Respiración antes o a la vez" = solo VNI + ambos.
- AUC por causa: casos = primer evento de esa causa dentro del horizonte; controles = otro
  evento antes del horizonte o seguimiento sin evento hasta el horizonte; los censurados antes
  del horizonte se excluyen.
- Calibración: deciles del riesgo predicho frente a la incidencia acumulada observada con
  Aalen-Johansen (lifelines). "Error de calibración" = media ponderada de |predicho − observado|
  entre deciles, en puntos porcentuales.

## Resultado principal: landmark = primera visita
| Horizonte | Causa | AUC | Casos | Controles | Excluidos (censura) | Riesgo medio predicho | Incidencia observada (AJ) | Error de calibración |
|---|---|---|---|---|---|---|---|---|
| 6 m | solo gastrostomia | 0.867 | 50 | 831 | 149 | 3.2 % | 4.8 % | 2.3 pp |
| 6 m | solo vni | 0.712 | 117 | 764 | 149 | 7.7 % | 11.0 % | 4.7 pp |
| 6 m | ambos | 0.845 | 11 | 870 | 149 | 2.1 % | 0.9 % | 1.4 pp |
| 6 m | muerte | 0.780 | 9 | 872 | 149 | 0.6 % | 0.6 % | 0.7 pp |
| 6 m | respiracion antes o a la vez | 0.731 | 128 | 753 | 149 | 9.8 % | 11.9 % | 3.9 pp |
| 12 m | solo gastrostomia | 0.841 | 90 | 570 | 370 | 5.8 % | 11.5 % | 5.9 pp |
| 12 m | solo vni | 0.714 | 205 | 455 | 370 | 15.1 % | 24.9 % | 9.5 pp |
| 12 m | ambos | 0.714 | 24 | 636 | 370 | 4.4 % | 3.1 % | 2.4 pp |
| 12 m | muerte | 0.780 | 20 | 640 | 370 | 1.0 % | 2.5 % | 1.8 pp |
| 12 m | respiracion antes o a la vez | 0.724 | 229 | 431 | 370 | 19.5 % | 28.0 % | 8.5 pp |

Gráfico: `results/calibracion_modelo_mensual_test_primera.png`

## Complemento: landmark = todas las visitas (varias filas por paciente)
Cada paciente aporta una fila por visita anterior a su primer evento, así que las filas no son
independientes: los AUC y la calibración son descriptivos (sin intervalos de confianza).

| Horizonte | Causa | AUC | Casos | Controles | Excluidos (censura) | Riesgo medio predicho | Incidencia observada (AJ) | Error de calibración |
|---|---|---|---|---|---|---|---|---|
| 6 m | solo gastrostomia | 0.883 | 411 | 4543 | 2372 | 5.3 % | 6.6 % | 2.0 pp |
| 6 m | solo vni | 0.757 | 874 | 4080 | 2372 | 12.0 % | 14.0 % | 3.1 pp |
| 6 m | ambos | 0.751 | 98 | 4856 | 2372 | 1.9 % | 1.5 % | 0.5 pp |
| 6 m | muerte | 0.829 | 144 | 4810 | 2372 | 1.4 % | 2.2 % | 0.9 pp |
| 6 m | respiracion antes o a la vez | 0.776 | 972 | 3982 | 2372 | 13.9 % | 15.5 % | 3.4 pp |
| 12 m | solo gastrostomia | 0.840 | 596 | 2526 | 4204 | 8.7 % | 13.3 % | 5.2 pp |
| 12 m | solo vni | 0.707 | 1225 | 1897 | 4204 | 20.4 % | 27.2 % | 8.0 pp |
| 12 m | ambos | 0.618 | 142 | 2980 | 4204 | 3.3 % | 3.2 % | 1.4 pp |
| 12 m | muerte | 0.714 | 226 | 2896 | 4204 | 2.3 % | 5.1 % | 3.3 pp |
| 12 m | respiracion antes o a la vez | 0.715 | 1367 | 1755 | 4204 | 23.7 % | 30.4 % | 7.1 pp |

Gráfico: `results/calibracion_modelo_mensual_test_todas.png`

## Asociaciones con p < 0,05 (OR por unidad clínica)
| Desenlace vs sin evento | Variable | Unidad | OR (IC 95 %) |
|---|---|---|---|
| solo gastrostomia | bulbar | por 1 punto más (0-12) | 0.67 (0.64–0.70) |
| solo gastrostomia | peso_pct_cambio | por 5 % de pérdida de peso | 1.36 (1.24–1.48) |
| solo gastrostomia | dfs | por 0,5 puntos/mes más | 1.29 (1.17–1.42) |
| solo gastrostomia | edad | por 10 años más | 1.12 (1.01–1.24) |
| solo vni | bulbar | por 1 punto más (0-12) | 1.10 (1.05–1.14) |
| solo vni | respiratoria | por 1 punto más (0-12) | 0.63 (0.60–0.65) |
| solo vni | vc | por 10 % más del previsto | 0.77 (0.73–0.80) |
| solo vni | dfs | por 0,5 puntos/mes más | 1.20 (1.11–1.29) |
| solo vni | pend_bulbar | por 1 punto/mes más | 0.77 (0.62–0.95) |
| solo vni | pend_vc | por 1 %/mes más | 0.96 (0.94–0.98) |
| solo vni | edad | por 10 años más | 1.16 (1.08–1.25) |
| solo vni | sexo_mujer | mujer vs hombre | 0.86 (0.74–1.00) |
| solo vni | mes_3_5 | meses 3-5 desde la entrada vs 0-2 | 1.59 (1.19–2.13) |
| solo vni | mes_6_8 | meses 6-8 desde la entrada vs 0-2 | 1.43 (1.04–1.97) |
| solo vni | mes_9_11 | meses 9-11 desde la entrada vs 0-2 | 1.80 (1.29–2.50) |
| solo vni | mes_12_mas | meses 12-+ desde la entrada vs 0-2 | 1.66 (1.17–2.36) |
| ambos | bulbar | por 1 punto más (0-12) | 0.82 (0.76–0.90) |
| ambos | respiratoria | por 1 punto más (0-12) | 0.81 (0.72–0.91) |
| ambos | vc | por 10 % más del previsto | 0.77 (0.68–0.87) |
| ambos | peso_pct_cambio | por 5 % de pérdida de peso | 1.39 (1.18–1.63) |
| ambos | dfs | por 0,5 puntos/mes más | 1.42 (1.20–1.68) |
| ambos | pend_vc | por 1 %/mes más | 0.93 (0.89–0.97) |
| ambos | edad | por 10 años más | 1.43 (1.19–1.73) |
| ambos | mes_3_5 | meses 3-5 desde la entrada vs 0-2 | 8.21 (2.79–24.13) |
| ambos | mes_6_8 | meses 6-8 desde la entrada vs 0-2 | 8.78 (2.82–27.35) |
| ambos | mes_9_11 | meses 9-11 desde la entrada vs 0-2 | 4.83 (1.42–16.41) |
| ambos | mes_12_mas | meses 12-+ desde la entrada vs 0-2 | 9.59 (2.85–32.30) |
| muerte | respiratoria | por 1 punto más (0-12) | 0.75 (0.67–0.84) |
| muerte | vc | por 10 % más del previsto | 0.62 (0.54–0.71) |
| muerte | peso_pct_cambio | por 5 % de pérdida de peso | 1.69 (1.43–2.00) |
| muerte | dfs | por 0,5 puntos/mes más | 1.70 (1.45–1.98) |
| muerte | edad | por 10 años más | 1.87 (1.53–2.27) |
| muerte | sexo_mujer | mujer vs hombre | 0.52 (0.34–0.80) |
| muerte | inicio_bulbar | inicio bulbar vs no bulbar | 0.35 (0.17–0.74) |

## Limitaciones
- Covariables congeladas en el landmark: la predicción a 12 meses no usa información posterior.
- El mes de la censura se observa solo en parte y entra con y = 0.
- El evento se fecha en la visita en que se detecta: retraso mediano ~20 días respecto al
  registro de "Gastrostomy tube insertion" (docs/validacion_etiqueta_gastrostomia.md).
- Gastrostomía y VNI son tratamientos recibidos, no necesidad clínica.

# Métricas del modelo multinomial (test)

Generado por `src/03_modelo_multinomial.py`.

- Modelo: scikit-learn LogisticRegression L2 (alpha=0.1; C=10). Riesgos competitivos en tiempo discreto (persona-mes), categoría de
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
| 6 m | solo gastrostomia | 0.866 | 50 | 831 | 149 | 3.2 % | 4.8 % | 2.6 pp |
| 6 m | solo vni | 0.711 | 117 | 764 | 149 | 7.7 % | 11.0 % | 4.5 pp |
| 6 m | ambos | 0.856 | 11 | 870 | 149 | 1.6 % | 0.9 % | 1.1 pp |
| 6 m | muerte | 0.757 | 9 | 872 | 149 | 0.6 % | 0.6 % | 0.5 pp |
| 6 m | respiracion antes o a la vez | 0.731 | 128 | 753 | 149 | 9.4 % | 11.9 % | 3.0 pp |
| 12 m | solo gastrostomia | 0.839 | 90 | 570 | 370 | 5.7 % | 11.5 % | 6.0 pp |
| 12 m | solo vni | 0.715 | 205 | 455 | 370 | 15.2 % | 24.9 % | 10.0 pp |
| 12 m | ambos | 0.723 | 24 | 636 | 370 | 3.4 % | 3.1 % | 1.4 pp |
| 12 m | muerte | 0.746 | 20 | 640 | 370 | 1.1 % | 2.5 % | 1.9 pp |
| 12 m | respiracion antes o a la vez | 0.728 | 229 | 431 | 370 | 18.6 % | 28.0 % | 9.7 pp |

Gráfico: `results/calibracion_modelo_mensual_test_primera.png`

## Complemento: landmark = todas las visitas (varias filas por paciente)
Cada paciente aporta una fila por visita anterior a su primer evento, así que las filas no son
independientes: los AUC y la calibración son descriptivos (sin intervalos de confianza).

| Horizonte | Causa | AUC | Casos | Controles | Excluidos (censura) | Riesgo medio predicho | Incidencia observada (AJ) | Error de calibración |
|---|---|---|---|---|---|---|---|---|
| 6 m | solo gastrostomia | 0.883 | 411 | 4543 | 2372 | 5.3 % | 6.6 % | 2.1 pp |
| 6 m | solo vni | 0.756 | 874 | 4080 | 2372 | 12.0 % | 14.0 % | 2.9 pp |
| 6 m | ambos | 0.768 | 98 | 4856 | 2372 | 1.8 % | 1.5 % | 0.3 pp |
| 6 m | muerte | 0.816 | 144 | 4810 | 2372 | 1.4 % | 2.2 % | 1.0 pp |
| 6 m | respiracion antes o a la vez | 0.775 | 972 | 3982 | 2372 | 13.8 % | 15.5 % | 3.1 pp |
| 12 m | solo gastrostomia | 0.838 | 596 | 2526 | 4204 | 8.6 % | 13.3 % | 5.6 pp |
| 12 m | solo vni | 0.707 | 1225 | 1897 | 4204 | 20.4 % | 27.2 % | 7.9 pp |
| 12 m | ambos | 0.634 | 142 | 2980 | 4204 | 3.0 % | 3.2 % | 1.2 pp |
| 12 m | muerte | 0.696 | 226 | 2896 | 4204 | 2.4 % | 5.1 % | 3.2 pp |
| 12 m | respiracion antes o a la vez | 0.717 | 1367 | 1755 | 4204 | 23.4 % | 30.4 % | 8.0 pp |

Gráfico: `results/calibracion_modelo_mensual_test_todas.png`

## Asociaciones con p < 0,05 (OR por unidad clínica; solo disponibles con MNLogit)
| Desenlace vs sin evento | Variable | Unidad | OR (IC 95 %) |
|---|---|---|---|


- MNLogit no convergió; se usó regresión logística multinomial L2 (alpha=0.1; C=10). La tabla OR contiene estimaciones puntuales; el ajuste regularizado no aporta IC ni valores p.

## Limitaciones
- Covariables congeladas en el landmark: la predicción a 12 meses no usa información posterior.
- El mes de la censura se observa solo en parte y entra con y = 0.
- El evento se fecha en la visita en que se detecta: retraso mediano ~20 días respecto al
  registro de "Gastrostomy tube insertion" (docs/validacion_etiqueta_gastrostomia.md).
- Gastrostomía y VNI son tratamientos recibidos, no necesidad clínica.

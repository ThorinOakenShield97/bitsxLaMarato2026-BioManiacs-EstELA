# Métricas del modelo landmark (principal) frente al modelo mensual

Generado por `src/03_modelo_landmark.py`.

## Diseño
- **Modelo principal (landmark):** cada visita sin evento previo es un landmark t0; filas
  s = 1..12 meses con las covariables de t0 congeladas; regresión logística multinomial
  (0 sin evento, 1 solo gastrostomía, 2 solo VNI, 3 ambos, 4 muerte). Reloj: meses desde el
  inicio de síntomas + horizonte s (sin meses desde la entrada al ensayo).
  37,190 landmarks de 5,152 pacientes; 234,978 filas landmark-mes.
- **Comparación (mensual):** modelo persona-mes con covariables actualizadas y mes desde la
  entrada, usado para predecir con covariables congeladas en t0.
- **Evaluación:** validación cruzada de 5 folds agrupada por paciente (semilla 42, mismos
  folds para los dos modelos); predicciones fuera de fold. Medianas de imputación aprendidas en
  cada train. AUC: casos = primer evento de esa causa en (t0, t0 + H]; controles = otro evento
  antes de H o seguimiento hasta H; censurados antes de H excluidos. IC 95 % por bootstrap de
  pacientes (500 réplicas). Calibración: deciles de riesgo frente a Aalen-Johansen;
  "error de calibración" = media ponderada de |predicho − observado| entre deciles. Para la
  primera visita se añaden AUC y Brier IPCW como análisis complementario: la curva de censura
  Kaplan–Meier se aprende en pacientes de train de cada fold, y los pesos 1/G(t) se truncaron a 20.
  Estos estimadores son puntuales y deben leerse junto con las métricas principales y la
  incidencia de Aalen–Johansen.

## Forma del horizonte (elegida por calibración en CV): **cuadratico**
| Métrica | Tramos (1-2, 3-6, 7-12) | Lineal + cuadrático |
|---|---|---|
| error de calibración medio (pp), primera visita | 1.5563 | 1.4481 |
| error de calibración medio (pp), todas las visitas | 1.3499 | 1.2884 |
| log-loss medio por fila (CV) | 0.2171 | 0.2167 |
| AUC medio, primera visita | 0.7554 | 0.7552 |

## Resultado principal: landmark = primera visita
| Horizonte | Causa | Casos / controles | AUC landmark [IC 95 %] | AUC mensual [IC 95 %] | Predicho / observado landmark | Predicho / observado mensual | Error calibración landmark / mensual | AUC IPCW landmark / mensual | Brier IPCW landmark / mensual |
|---|---|---|---|---|---|---|---|---|---|
| 6 m | solo gastrostomia | 272 / 4121 | 0.841 [0.814–0.865] | 0.842 [0.816–0.866] | 5.8 % / 5.2 % | 3.3 % / 5.2 % | 0.7 / 2.0 pp | 0.842 / 0.843 | 0.046 / 0.048 |
| 6 m | solo vni | 566 / 3827 | 0.714 [0.689–0.736] | 0.708 [0.683–0.730] | 12.1 % / 10.5 % | 8.4 % / 10.5 % | 1.7 / 2.7 pp | 0.713 / 0.707 | 0.097 / 0.099 |
| 6 m | ambos | 68 / 4325 | 0.800 [0.754–0.841] | 0.799 [0.754–0.838] | 1.5 % / 1.2 % | 1.0 % / 1.2 % | 0.3 / 0.4 pp | 0.803 / 0.802 | 0.014 / 0.014 |
| 6 m | muerte | 54 / 4339 | 0.794 [0.739–0.849] | 0.750 [0.688–0.814] | 1.2 % / 1.1 % | 0.5 % / 1.1 % | 0.3 / 0.5 pp | 0.793 / 0.747 | 0.011 / 0.011 |
| 6 m | respiracion antes o a la vez | 634 / 3759 | 0.723 [0.700–0.743] | 0.716 [0.693–0.737] | 13.6 % / 11.7 % | 9.4 % / 11.7 % | 1.9 / 2.5 pp | 0.722 / 0.716 | 0.106 / 0.108 |
| 12 m | solo gastrostomia | 513 / 2752 | 0.822 [0.799–0.841] | 0.817 [0.794–0.836] | 12.6 % / 12.4 % | 5.8 % / 12.4 % | 2.2 / 6.5 pp | 0.822 / 0.818 | 0.090 / 0.102 |
| 12 m | solo vni | 989 / 2276 | 0.705 [0.684–0.724] | 0.687 [0.667–0.703] | 24.7 % / 24.1 % | 16.6 % / 24.1 % | 2.9 / 7.6 pp | 0.705 / 0.687 | 0.168 / 0.179 |
| 12 m | ambos | 134 / 3131 | 0.706 [0.667–0.744] | 0.719 [0.682–0.757] | 3.4 % / 3.4 % | 2.1 % / 3.4 % | 0.9 / 1.4 pp | 0.721 / 0.736 | 0.032 / 0.032 |
| 12 m | muerte | 114 / 3151 | 0.735 [0.698–0.779] | 0.715 [0.672–0.759] | 3.0 % / 2.8 % | 1.0 % / 2.8 % | 0.8 / 1.8 pp | 0.743 / 0.724 | 0.027 / 0.028 |
| 12 m | respiracion antes o a la vez | 1123 / 2142 | 0.711 [0.691–0.732] | 0.694 [0.675–0.712] | 28.1 % / 27.4 % | 18.7 % / 27.4 % | 2.9 / 8.6 pp | 0.712 / 0.696 | 0.180 / 0.194 |

Gráficos: `results/calibracion_landmark_primera.png` (landmark) y
`results/calibracion_modelo_mensual.png` (mensual con covariables congeladas).

## Complemento: landmark = todas las visitas (varias filas por paciente)
Cada paciente aporta una fila por visita anterior a su primer evento; el bootstrap remuestrea
pacientes, así que los IC tienen en cuenta esa dependencia.

| Horizonte | Causa | Casos / controles | AUC landmark [IC 95 %] | AUC mensual [IC 95 %] | Predicho / observado landmark | Predicho / observado mensual | Error calibración landmark / mensual | AUC IPCW landmark / mensual | Brier IPCW landmark / mensual |
|---|---|---|---|---|---|---|---|---|---|
| 6 m | solo gastrostomia | 2147 / 23867 | 0.865 [0.850–0.879] | 0.865 [0.851–0.879] | 6.8 % / 6.6 % | 5.5 % / 6.6 % | 1.0 / 1.5 pp | — | — |
| 6 m | solo vni | 4170 / 21844 | 0.745 [0.729–0.758] | 0.740 [0.725–0.752] | 13.6 % / 12.7 % | 11.8 % / 12.7 % | 1.4 / 1.9 pp | — | — |
| 6 m | ambos | 586 / 25428 | 0.785 [0.755–0.818] | 0.783 [0.754–0.812] | 1.8 % / 1.8 % | 1.6 % / 1.8 % | 0.3 / 0.4 pp | — | — |
| 6 m | muerte | 694 / 25320 | 0.833 [0.806–0.860] | 0.818 [0.786–0.845] | 2.4 % / 2.1 % | 1.4 % / 2.1 % | 0.2 / 0.8 pp | — | — |
| 6 m | respiracion antes o a la vez | 4756 / 21258 | 0.751 [0.738–0.765] | 0.747 [0.735–0.760] | 15.4 % / 14.5 % | 13.4 % / 14.5 % | 1.7 / 2.1 pp | — | — |
| 12 m | solo gastrostomia | 3204 / 13028 | 0.831 [0.812–0.851] | 0.824 [0.807–0.844] | 13.4 % / 13.8 % | 8.8 % / 13.8 % | 2.0 / 5.4 pp | — | — |
| 12 m | solo vni | 6033 / 10199 | 0.707 [0.689–0.724] | 0.690 [0.674–0.706] | 26.1 % / 25.6 % | 20.4 % / 25.6 % | 2.4 / 7.0 pp | — | — |
| 12 m | ambos | 865 / 15367 | 0.667 [0.627–0.714] | 0.674 [0.638–0.715] | 3.7 % / 3.7 % | 2.5 % / 3.7 % | 0.4 / 1.4 pp | — | — |
| 12 m | muerte | 1046 / 15186 | 0.745 [0.717–0.775] | 0.733 [0.703–0.760] | 5.1 % / 4.5 % | 2.4 % / 4.5 % | 0.8 / 2.6 pp | — | — |
| 12 m | respiracion antes o a la vez | 6898 / 9334 | 0.706 [0.689–0.722] | 0.691 [0.675–0.707] | 29.8 % / 29.3 % | 22.9 % / 29.3 % | 2.7 / 8.3 pp | — | — |

Gráfico: `results/calibracion_landmark_todas.png`.

## Baseline externo AF-PM de Lizio et al. (6 meses)
Se aplicó la ecuación publicada sin reentrenarla (edad en años, subescala bulbar y FVC %); se
excluyeron landmarks sin FVC medida como FVC (no se sustituyó por SVC) o covariables completas.
El desenlace comparable es la primera gastrostomía o empate con VNI; VNI/muerte antes de 6 meses
cuentan como eventos competidores, el seguimiento censurado antes de 6 meses se excluye. Es una
comparación exploratoria entre cohortes y etiquetas distintas, no una validación clínica.

| Modelo | N con predictores (AUC/Brier evaluable) | Casos | AUC | Brier | Riesgo medio predicho / incidencia AJ | AUC super-landmark OOF | Brier super-landmark OOF |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lizio AF-PM | 1,183 (AUC/Brier 989) | 74 | 0.799 | 0.081 | 15.2 % / 5.9 % | 0.801 | 0.057 |

## Odds ratios del modelo final y asociaciones (si hay inferencia disponible)
Tabla completa en `results/odds_ratios.csv`; gráfico en `results/odds_ratios.png`. Los OR son
por mes de horizonte (odds de cada evento frente a seguir sin evento ese mes).

| Desenlace vs sin evento | Variable | Unidad | OR (IC 95 %) |
|---|---|---|---|


## Limitaciones
- El evento se fecha en la visita en que se detecta (retraso mediano ~20 días frente a
  "Gastrostomy tube insertion"); el último mes antes de la censura se observa solo en parte.
- La muerte cuenta como evento solo si ocurre <= 30 días tras la última visita (decisión 7);
  con 60 o 90 días habría más muertes (ver docs/comprobaciones_etiquetas.md).
- Gastrostomía y VNI son tratamientos recibidos, no necesidad clínica.
- Validación solo interna (PRO-ACT); falta la externa en ASSESS ALL ALS.

<!-- sensibilidad ventana muerte: generado por src/04_sensibilidad_ventana_muerte.py -->
## Sensibilidad: ventana de la muerte tras la última visita (decisión 7)
Mismo modelo landmark, misma CV (5 folds por paciente, semilla 42), landmark = primera visita. Cada celda: AUC · predicho / observado (Aalen-Johansen). Ventanas de 1, 2 y 3 meses (30,44 · m días).

| Horizonte | Causa | 30 días (145 muertes) | 60 días (230 muertes) | 90 días (276 muertes) |
|---|---|---|---|---|
| 6 m | solo gastrostomia | 0.841 · 5.8 / 5.2 % | 0.841 · 5.8 / 5.1 % | 0.840 · 5.7 / 5.2 % |
| 6 m | solo vni | 0.714 · 12.1 / 10.5 % | 0.712 · 12.0 / 10.4 % | 0.710 · 11.8 / 10.5 % |
| 6 m | muerte | 0.794 · 1.2 / 1.1 % | 0.780 · 1.9 / 1.5 % | 0.767 · 2.4 / 1.7 % |
| 6 m | respiracion antes o a la vez | 0.723 · 13.6 / 11.7 % | 0.721 · 13.5 / 11.6 % | 0.719 · 13.3 / 11.7 % |
| 12 m | solo gastrostomia | 0.822 · 12.6 / 12.4 % | 0.822 · 12.4 / 12.3 % | 0.821 · 12.3 / 12.2 % |
| 12 m | solo vni | 0.705 · 24.7 / 24.1 % | 0.697 · 24.3 / 23.8 % | 0.693 · 24.0 / 23.7 % |
| 12 m | muerte | 0.735 · 3.0 / 2.8 % | 0.734 · 4.6 / 4.7 % | 0.720 · 5.6 / 5.6 % |
| 12 m | respiracion antes o a la vez | 0.711 · 28.1 / 27.4 % | 0.702 · 27.6 / 27.1 % | 0.698 · 27.3 / 27.0 % |

**Conclusión:** en gastrostomía y VNI el cambio máximo entre 30 y 60/90 días es de 1.2 puntos (AUC × 100, riesgo predicho u observado), por debajo de 2 puntos: **se mantiene la ventana de 30 días como principal**. Lo que sí cambia es la muerte como primer evento: a 12 meses pasa de 2.8 % a 5.6 % observada con 90 días, así que la probabilidad de muerte sin evento previo del modelo principal es una estimación baja.
<!-- fin sensibilidad -->

## Inferencia

El modelo final usó regularización L2; se informan OR puntuales, sin errores estándar agrupados, intervalos de confianza ni valores p.

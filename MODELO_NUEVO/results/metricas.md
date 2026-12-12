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
  "error de calibración" = media ponderada de |predicho − observado| entre deciles.

## Forma del horizonte (elegida por calibración en CV): **cuadratico**
| Métrica | Tramos (1-2, 3-6, 7-12) | Lineal + cuadrático |
|---|---|---|
| error de calibración medio (pp), primera visita | 1.4806 | 1.3722 |
| error de calibración medio (pp), todas las visitas | 1.3449 | 1.2846 |
| log-loss medio por fila (CV) | 0.2172 | 0.2167 |
| AUC medio, primera visita | 0.7543 | 0.7545 |

## Resultado principal: landmark = primera visita
| Horizonte | Causa | Casos / controles | AUC landmark [IC 95 %] | AUC mensual [IC 95 %] | Predicho / observado landmark | Predicho / observado mensual | Error calibración landmark / mensual |
|---|---|---|---|---|---|---|---|
| 6 m | solo gastrostomia | 272 / 4121 | 0.843 [0.817–0.867] | 0.844 [0.819–0.867] | 5.8 % / 5.2 % | 3.3 % / 5.2 % | 0.8 / 2.0 pp |
| 6 m | solo vni | 566 / 3827 | 0.712 [0.687–0.734] | 0.705 [0.680–0.728] | 12.0 % / 10.5 % | 8.3 % / 10.5 % | 1.7 / 2.6 pp |
| 6 m | ambos | 68 / 4325 | 0.793 [0.749–0.837] | 0.794 [0.750–0.835] | 1.6 % / 1.2 % | 1.4 % / 1.2 % | 0.4 / 0.4 pp |
| 6 m | muerte | 54 / 4339 | 0.789 [0.727–0.851] | 0.760 [0.691–0.825] | 1.2 % / 1.1 % | 0.6 % / 1.1 % | 0.4 / 0.5 pp |
| 6 m | respiracion antes o a la vez | 634 / 3759 | 0.721 [0.699–0.742] | 0.716 [0.693–0.737] | 13.6 % / 11.7 % | 9.7 % / 11.7 % | 1.9 / 2.1 pp |
| 12 m | solo gastrostomia | 513 / 2752 | 0.824 [0.803–0.843] | 0.819 [0.796–0.837] | 12.6 % / 12.4 % | 5.7 % / 12.4 % | 2.0 / 6.6 pp |
| 12 m | solo vni | 989 / 2276 | 0.705 [0.684–0.722] | 0.684 [0.665–0.701] | 24.7 % / 24.1 % | 16.4 % / 24.1 % | 2.4 / 7.8 pp |
| 12 m | ambos | 134 / 3131 | 0.704 [0.663–0.742] | 0.714 [0.677–0.752] | 3.3 % / 3.4 % | 3.1 % / 3.4 % | 0.7 / 0.9 pp |
| 12 m | muerte | 114 / 3151 | 0.742 [0.701–0.783] | 0.725 [0.680–0.769] | 3.1 % / 2.8 % | 1.0 % / 2.8 % | 0.4 / 1.8 pp |
| 12 m | respiracion antes o a la vez | 1123 / 2142 | 0.712 [0.691–0.732] | 0.694 [0.674–0.712] | 28.0 % / 27.4 % | 19.5 % / 27.4 % | 3.0 / 8.0 pp |

Gráficos: `results/calibracion_landmark_primera.png` (landmark) y
`results/calibracion_modelo_mensual.png` (mensual con covariables congeladas).

## Complemento: landmark = todas las visitas (varias filas por paciente)
Cada paciente aporta una fila por visita anterior a su primer evento; el bootstrap remuestrea
pacientes, así que los IC tienen en cuenta esa dependencia.

| Horizonte | Causa | Casos / controles | AUC landmark [IC 95 %] | AUC mensual [IC 95 %] | Predicho / observado landmark | Predicho / observado mensual | Error calibración landmark / mensual |
|---|---|---|---|---|---|---|---|
| 6 m | solo gastrostomia | 2147 / 23867 | 0.866 [0.850–0.879] | 0.866 [0.852–0.880] | 6.8 % / 6.6 % | 5.5 % / 6.6 % | 1.0 / 1.5 pp |
| 6 m | solo vni | 4170 / 21844 | 0.744 [0.729–0.757] | 0.738 [0.724–0.751] | 13.5 % / 12.7 % | 11.8 % / 12.7 % | 1.4 / 1.7 pp |
| 6 m | ambos | 586 / 25428 | 0.780 [0.749–0.813] | 0.773 [0.742–0.803] | 1.9 % / 1.8 % | 1.7 % / 1.8 % | 0.3 / 0.4 pp |
| 6 m | muerte | 694 / 25320 | 0.833 [0.805–0.860] | 0.824 [0.792–0.853] | 2.4 % / 2.1 % | 1.4 % / 2.1 % | 0.2 / 0.8 pp |
| 6 m | respiracion antes o a la vez | 4756 / 21258 | 0.751 [0.738–0.764] | 0.747 [0.734–0.760] | 15.4 % / 14.5 % | 13.5 % / 14.5 % | 1.5 / 2.2 pp |
| 12 m | solo gastrostomia | 3204 / 13028 | 0.832 [0.812–0.852] | 0.826 [0.809–0.845] | 13.3 % / 13.8 % | 8.8 % / 13.8 % | 1.9 / 5.4 pp |
| 12 m | solo vni | 6033 / 10199 | 0.707 [0.689–0.724] | 0.689 [0.673–0.705] | 26.2 % / 25.6 % | 20.3 % / 25.6 % | 2.4 / 6.9 pp |
| 12 m | ambos | 865 / 15367 | 0.664 [0.624–0.713] | 0.664 [0.626–0.707] | 3.7 % / 3.7 % | 2.8 % / 3.7 % | 0.5 / 1.2 pp |
| 12 m | muerte | 1046 / 15186 | 0.751 [0.724–0.783] | 0.744 [0.715–0.772] | 5.2 % / 4.5 % | 2.4 % / 4.5 % | 0.9 / 2.5 pp |
| 12 m | respiracion antes o a la vez | 6898 / 9334 | 0.706 [0.689–0.722] | 0.690 [0.674–0.707] | 29.8 % / 29.3 % | 23.2 % / 29.3 % | 2.7 / 7.9 pp |

Gráfico: `results/calibracion_landmark_todas.png`.

## Odds ratios del modelo final (todos los pacientes, EE agrupados por paciente), p < 0,05
Tabla completa en `results/odds_ratios.csv`; gráfico en `results/odds_ratios.png`. Los OR son
por mes de horizonte (odds de cada evento frente a seguir sin evento ese mes).

| Desenlace vs sin evento | Variable | Unidad | OR (IC 95 %) |
|---|---|---|---|
| solo gastrostomia | bulbar | por 1 punto más (0-12) | 0.68 (0.65–0.71) |
| solo gastrostomia | peso_pct_cambio | por 5 % de pérdida de peso | 1.37 (1.23–1.53) |
| solo gastrostomia | dfs | por 0,5 puntos/mes más | 1.29 (1.14–1.45) |
| solo gastrostomia | edad | por 10 años más | 1.18 (1.07–1.31) |
| solo gastrostomia | meses_desde_inicio | por 12 meses más desde el inicio de síntomas | 0.77 (0.67–0.88) |
| solo gastrostomia | inicio_bulbar | inicio bulbar vs no bulbar | 1.32 (1.00–1.75) |
| solo gastrostomia | s | horizonte, término lineal (por 1 mes) | 1.45 (1.38–1.53) |
| solo gastrostomia | s2 | horizonte, término cuadrático (por 1 mes²) | 0.98 (0.98–0.99) |
| solo vni | bulbar | por 1 punto más (0-12) | 1.09 (1.04–1.14) |
| solo vni | respiratoria | por 1 punto más (0-12) | 0.73 (0.69–0.76) |
| solo vni | vc | por 10 % más del previsto | 0.79 (0.76–0.83) |
| solo vni | peso_pct_cambio | por 5 % de pérdida de peso | 1.10 (1.00–1.20) |
| solo vni | dfs | por 0,5 puntos/mes más | 1.45 (1.34–1.56) |
| solo vni | pend_vc | por 1 %/mes más | 0.98 (0.97–0.99) |
| solo vni | edad | por 10 años más | 1.26 (1.17–1.34) |
| solo vni | sexo_mujer | mujer vs hombre | 0.83 (0.72–0.97) |
| solo vni | s | horizonte, término lineal (por 1 mes) | 1.36 (1.32–1.41) |
| solo vni | s2 | horizonte, término cuadrático (por 1 mes²) | 0.98 (0.98–0.99) |
| ambos | bulbar | por 1 punto más (0-12) | 0.83 (0.76–0.91) |
| ambos | respiratoria | por 1 punto más (0-12) | 0.89 (0.80–1.00) |
| ambos | vc | por 10 % más del previsto | 0.76 (0.69–0.84) |
| ambos | peso_pct_cambio | por 5 % de pérdida de peso | 1.31 (1.10–1.56) |
| ambos | dfs | por 0,5 puntos/mes más | 1.64 (1.38–1.95) |
| ambos | pend_vc | por 1 %/mes más | 0.97 (0.94–0.99) |
| ambos | edad | por 10 años más | 1.38 (1.15–1.66) |
| ambos | s | horizonte, término lineal (por 1 mes) | 1.68 (1.53–1.84) |
| ambos | s2 | horizonte, término cuadrático (por 1 mes²) | 0.97 (0.96–0.98) |
| muerte | respiratoria | por 1 punto más (0-12) | 0.79 (0.71–0.88) |
| muerte | vc | por 10 % más del previsto | 0.71 (0.64–0.79) |
| muerte | peso_pct_cambio | por 5 % de pérdida de peso | 1.74 (1.52–1.98) |
| muerte | dfs | por 0,5 puntos/mes más | 1.84 (1.56–2.19) |
| muerte | edad | por 10 años más | 1.84 (1.56–2.17) |
| muerte | meses_desde_inicio | por 12 meses más desde el inicio de síntomas | 1.31 (1.01–1.70) |
| muerte | inicio_bulbar | inicio bulbar vs no bulbar | 0.36 (0.17–0.78) |
| muerte | s | horizonte, término lineal (por 1 mes) | 1.31 (1.23–1.40) |
| muerte | s2 | horizonte, término cuadrático (por 1 mes²) | 0.99 (0.99–1.00) |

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
| 6 m | solo gastrostomia | 0.843 · 5.8 / 5.2 % | 0.843 · 5.8 / 5.1 % | 0.843 · 5.7 / 5.2 % |
| 6 m | solo vni | 0.712 · 12.0 / 10.5 % | 0.710 · 11.9 / 10.4 % | 0.709 · 11.8 / 10.5 % |
| 6 m | muerte | 0.789 · 1.2 / 1.1 % | 0.780 · 1.9 / 1.5 % | 0.771 · 2.3 / 1.7 % |
| 6 m | respiracion antes o a la vez | 0.721 · 13.6 / 11.7 % | 0.719 · 13.5 / 11.6 % | 0.718 · 13.4 / 11.7 % |
| 12 m | solo gastrostomia | 0.824 · 12.6 / 12.4 % | 0.825 · 12.4 / 12.3 % | 0.824 · 12.3 / 12.2 % |
| 12 m | solo vni | 0.705 · 24.7 / 24.1 % | 0.696 · 24.3 / 23.8 % | 0.692 · 24.1 / 23.7 % |
| 12 m | muerte | 0.742 · 3.1 / 2.8 % | 0.736 · 4.7 / 4.7 % | 0.723 · 5.6 / 5.6 % |
| 12 m | respiracion antes o a la vez | 0.712 · 28.0 / 27.4 % | 0.702 · 27.6 / 27.1 % | 0.698 · 27.3 / 27.0 % |

**Conclusión:** en gastrostomía y VNI el cambio máximo entre 30 y 60/90 días es de 1.3 puntos (AUC × 100, riesgo predicho u observado), por debajo de 2 puntos: **se mantiene la ventana de 30 días como principal**. Lo que sí cambia es la muerte como primer evento: a 12 meses pasa de 2.8 % a 5.6 % observada con 90 días, así que la probabilidad de muerte sin evento previo del modelo principal es una estimación baja.
<!-- fin sensibilidad -->

## Interpretación clínica

**1. Cuando la función bulbar está conservada, lo primero suele ser la ventilación.** Cada punto
más en la subescala bulbar (habla, salivación, deglución; 0-12) reduce las odds de necesitar la
gastrostomía sin VNI ese mes (OR 0,68; IC 95 % 0,65–0,71) y, en cambio, las aumenta
ligeramente para la VNI sin gastrostomía (OR 1,09; IC 95 % 1,04–1,14). Es decir, a igualdad del
resto de factores, quien todavía traga y habla bien tiene más probabilidad de que su primer
tratamiento sea respiratorio que nutricional. Esto concuerda con lo descrito con el estadiaje de
King's: en la ELA de inicio espinal la afectación respiratoria (VNI) suele llegar antes que la
nutricional (gastrostomía), y en la de inicio bulbar ocurre al revés. Para el paciente, un valor
alto de "respiración antes o a la vez" es una señal para hablar pronto de la gastrostomía, antes de
que la función respiratoria haga el procedimiento más arriesgado.

**2. El inicio bulbar no "protege" de la muerte.** El OR del inicio bulbar para muerte es
bajo (OR 0,36; IC 95 % 0,17–0,78), pero esa "muerte" significa *morir sin haber recibido antes
gastrostomía ni VNI*. Los pacientes con inicio bulbar reciben antes la gastrostomía (OR
1,32; IC 95 % 1,00–1,75 para gastrostomía primero), así que salen antes del grupo
en riesgo por esa vía y les queda menos ocasión de morir "sin evento previo". Es un efecto de los
riesgos competitivos: el modelo describe qué ocurre primero, no el riesgo total de morir, que en la
ELA de inicio bulbar no es menor. Por eso los OR de una causa nunca deben leerse aislados: hay que
mirar las incidencias acumuladas de todas las causas a la vez.

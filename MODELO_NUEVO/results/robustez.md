# Robustez del modelo landmark

Generado por `src/05_robustez.py`. Mismos folds (5, por paciente, semilla 42) y mismo código de evaluación que `03_modelo_landmark.py`: casos = primer evento de la causa dentro del horizonte; controles = otro evento antes o seguimiento hasta el horizonte; censurados antes del horizonte excluidos; observado = Aalen-Johansen; IC 95 % por bootstrap de pacientes (500 réplicas). Landmark = primera visita.

## A. Sensibilidad solo gastrostomía (todos los pacientes con ALSFRS)
- Muestra de sensibilidad: 8,892 pacientes (3,469 solo con ALSFRS original), 68,701 landmarks, 484,797 filas landmark-mes. Primer evento: gastrostomía 1,648, muerte 487, censurados 6,757 (la VNI no es evento).
- Modelo landmark con 3 salidas (0 sin evento, 1 gastrostomía, 2 muerte) y los mismos predictores que el principal salvo la subescala respiratoria (no existe en el ALSFRS original), más `escala_original` (0/1) y `vni_basal`.
- `escala_original` coincide con "VNI basal no observada" en el 100.00 % de las visitas (cada paciente usa una sola escala), así que un único indicador cubre ambos; `vni_basal` se imputa a 0 cuando no se observa.
- **ΔFS en la escala original: aproximación.** (40 − ALSFRS_Total) / meses desde el inicio × 48/40, para ponerlo en la escala de 48 puntos. Las dos escalas no son equivalentes ítem a ítem (el ALSFRS original tiene un único ítem respiratorio), así que el ΔFS reescalado es solo comparable de forma aproximada; `escala_original` absorbe la diferencia media. Se consideran no plausibles (NaN + indicador) los valores con ALSFRS_Total fuera de 0-40, con menos de 1 mes desde el inicio de síntomas (el ΔFS se dispara: hasta 73 puntos/mes) o por encima del máximo observado con ALSFRS-R (5.85): 16 visitas.
- Folds: los pacientes de la muestra principal conservan su fold; los 3,740 nuevos se reparten con la misma semilla.

### Discriminación y calibración (primera visita)
| Modelo | Horizonte | Causa | n | Casos / controles | AUC [IC 95 %] | Predicho / observado |
|---|---|---|---|---|---|---|
| Principal (5 salidas; muestra principal) | 6 m | gastrostomía | 5,152 | 340 / 4053 | 0.841 [0.819–0.863] | 7.4 % / 6.4 % |
| Principal (5 salidas; muestra principal) | 6 m | muerte | 5,152 | 54 / 4339 | 0.789 [0.727–0.851] | 1.2 % / 1.1 % |
| Principal (5 salidas; muestra principal) | 12 m | gastrostomía | 5,152 | 647 / 2618 | 0.819 [0.797–0.839] | 15.9 % / 15.8 % |
| Principal (5 salidas; muestra principal) | 12 m | muerte | 5,152 | 114 / 3151 | 0.742 [0.701–0.783] | 3.1 % / 2.8 % |
| Sensibilidad (3 salidas; todos) | 6 m | gastrostomía | 8,892 | 642 / 7010 | 0.866 [0.853–0.879] | 8.2 % / 6.8 % |
| Sensibilidad (3 salidas; todos) | 6 m | muerte | 8,892 | 184 / 7468 | 0.813 [0.781–0.842] | 2.6 % / 2.1 % |
| Sensibilidad (3 salidas; todos) | 12 m | gastrostomía | 8,892 | 1296 / 4048 | 0.859 [0.847–0.870] | 19.2 % / 18.2 % |
| Sensibilidad (3 salidas; todos) | 12 m | muerte | 8,892 | 367 / 4977 | 0.787 [0.765–0.807] | 5.8 % / 5.1 % |
| Sensibilidad (3 salidas; solo pacientes de la muestra principal) | 6 m | gastrostomía | 5,152 | 382 / 3929 | 0.843 [0.821–0.864] | 9.2 % / 6.9 % |
| Sensibilidad (3 salidas; solo pacientes de la muestra principal) | 6 m | muerte | 5,152 | 70 / 4241 | 0.806 [0.755–0.852] | 2.2 % / 1.3 % |
| Sensibilidad (3 salidas; solo pacientes de la muestra principal) | 12 m | gastrostomía | 5,152 | 818 / 2072 | 0.835 [0.818–0.852] | 21.8 % / 21.0 % |
| Sensibilidad (3 salidas; solo pacientes de la muestra principal) | 12 m | muerte | 5,152 | 162 / 2728 | 0.785 [0.749–0.820] | 5.1 % / 4.1 % |

En el modelo principal, gastrostomía = solo gastrostomía + ambos.

### Odds ratios (por mes de horizonte; EE agrupados por paciente)
| Variable | Sensibilidad: gastrostomía | Principal: solo gastrostomía | Principal: ambos | Sensibilidad: muerte | Principal: muerte |
|---|---|---|---|---|---|
| Bulbar (+1 punto) | 0.72 (0.70–0.74) | 0.68 (0.65–0.71) | 0.83 (0.76–0.91) | 0.96 (0.92–1.01) | 0.95 (0.87–1.04) |
| Peso (5 % de pérdida) | 1.32 (1.25–1.40) | 1.37 (1.23–1.53) | 1.31 (1.10–1.56) | 1.50 (1.39–1.63) | 1.74 (1.52–1.98) |
| ΔFS (+0,5 puntos/mes) | 1.29 (1.22–1.38) | 1.29 (1.14–1.45) | 1.64 (1.39–1.95) | 1.53 (1.40–1.67) | 1.84 (1.55–2.19) |
| Edad (+10 años) | 1.17 (1.10–1.23) | 1.18 (1.07–1.31) | 1.38 (1.15–1.66) | 1.79 (1.62–1.96) | 1.84 (1.56–2.17) |
| ALSFRS original (vs R) | 0.51 (0.43–0.60) | — | — | 1.10 (0.84–1.44) | — |
| VNI basal | 1.02 (0.76–1.36) | — | — | 0.48 (0.24–1.00) | — |

Tabla completa: `results/odds_ratios_sensibilidad.csv`. Gráfico: `results/robustez_or_sensibilidad.png`.

## B. Comparación con Lizio 2026 (AF-PM), gastrostomía a 6 meses
Referencia: Lizio A, Lops J, Farè M, Pezzera S, Piras R, Sideri R, Tornabene D, Lunetta C, Diamanti L, Sansone VA, Cerri F. Development and validation of predictive models for 6-month gastrostomy timing in amyotrophic lateral sclerosis. BMJ Neurol Open. 2026;8:e001336. doi:10.1136/bmjno-2025-001336.

AF-PM: logit(p) = 3,324 + 0,073·edad − 0,694·bulbar − 0,032·FVC%, aplicado sin reentrenar en la primera visita de la muestra principal. Desenlace: solo gastrostomía o ambos en 6 meses. Nuestro modelo: predicción fuera de fold (CV). Mismos pacientes y mismas réplicas bootstrap para los dos modelos (diferencia pareada).
- No aplicable (faltan variables): 701 sin edad; 1,123 sin capacidad vital.
- Los pacientes con solo SVC se analizan aparte, sustituyendo FVC% por SVC% (la fórmula está hecha con FVC).

| Grupo | Modelo | n | Casos / controles (% casos) | AUC [IC 95 %] | Brier | Predicho / observado | Error de calibración (deciles) |
|---|---|---|---|---|---|---|---|
| FVC% | Lizio AF-PM (sin reentrenar) | 1,183 | 74 / 915 (7.5 %) | 0.799 [0.740–0.847] | 0.081 | 15.2 % / 5.9 % | 9.4 pp |
| FVC% | Nuestro modelo landmark (CV) | 1,183 | 74 / 915 (7.5 %) | 0.808 [0.750–0.856] | 0.057 | 7.3 % / 5.9 % | 1.5 pp |
| SVC% en lugar de FVC% | Lizio AF-PM (sin reentrenar) | 2,145 | 124 / 1562 (7.4 %) | 0.831 [0.787–0.864] | 0.094 | 17.9 % / 6.0 % | 12.2 pp |
| SVC% en lugar de FVC% | Nuestro modelo landmark (CV) | 2,145 | 124 / 1562 (7.4 %) | 0.852 [0.815–0.884] | 0.057 | 7.0 % / 6.0 % | 1.6 pp |

- FVC%: diferencia de AUC (nuestro − Lizio) = +0.009 [IC 95 % -0.014 a +0.032].
- SVC% en lugar de FVC%: diferencia de AUC (nuestro − Lizio) = +0.021 [IC 95 % +0.002 a +0.039].

Gráfico: `results/robustez_lizio_calibracion.png`.

**Por qué difieren.** AF-PM predice una probabilidad binaria de gastrostomía a 6 meses y se desarrolló en una cohorte clínica italiana con un 52 % de eventos, pacientes en fases más avanzadas y una indicación de gastrostomía decidida en consulta. En PRO-ACT (ensayos clínicos, pacientes más leves al entrar) la gastrostomía a 6 meses es mucho menos frecuente, así que el intercepto de AF-PM está pensado para un riesgo basal mucho más alto y sus probabilidades salen sobreestimadas aunque ordene bien a los pacientes. Además AF-PM no tiene en cuenta los riesgos competitivos (VNI o muerte antes) y usa solo 3 variables, mientras que el nuestro se ajustó en esta población. La comparación justa para la discriminación es el AUC; la calibración de AF-PM aquí refleja sobre todo la diferencia de población, no un error de la fórmula.

## C. Discriminación y calibración por subgrupos (12 meses, primera visita)
Se marcan con ⚠ los subgrupos con |predicho − observado| > 5 puntos. AUC solo con >= 10 casos. Terciles de ΔFS calculados en la primera visita de la muestra principal.

| Variable | Subgrupo | Causa | n | Casos | AUC [IC 95 %] | Predicho / observado | Diferencia |
|---|---|---|---|---|---|---|---|
| Inicio | bulbar | solo gastrostomía | 854 | 265 | 0.720 [0.679–0.756] | 32.8 % / 36.3 % | -3.5 pp |
| Inicio | bulbar | solo VNI | 854 | 138 | 0.706 [0.652–0.754] | 20.0 % / 19.0 % | +1.0 pp |
| Inicio | bulbar | respiración antes o a la vez | 854 | 178 | 0.696 [0.645–0.741] | 25.1 % / 24.7 % | +0.4 pp |
| Inicio | no bulbar | solo gastrostomía | 3,882 | 203 | 0.746 [0.709–0.786] | 8.0 % / 6.9 % | +1.1 pp |
| Inicio | no bulbar | solo VNI | 3,882 | 771 | 0.695 [0.671–0.718] | 25.7 % / 25.1 % | +0.6 pp |
| Inicio | no bulbar | respiración antes o a la vez | 3,882 | 848 | 0.711 [0.691–0.733] | 28.5 % / 27.7 % | +0.8 pp |
| Inicio | desconocido | solo gastrostomía | 416 | 45 | 0.813 [0.749–0.878] | 13.3 % / 16.2 % | -2.9 pp |
| Inicio | desconocido | solo VNI | 416 | 80 | 0.685 [0.616–0.765] | 25.0 % / 26.5 % | -1.4 pp |
| Inicio | desconocido | respiración antes o a la vez | 416 | 97 | 0.672 [0.602–0.743] | 30.1 % / 31.9 % | -1.8 pp |
| ΔFS | lento (< 0.39) | solo gastrostomía | 1,654 | 84 | 0.807 [0.751–0.863] | 7.8 % / 6.4 % | +1.4 pp |
| ΔFS | lento (< 0.39) | solo VNI | 1,654 | 200 | 0.708 [0.666–0.747] | 19.5 % / 15.4 % | +4.1 pp |
| ΔFS | lento (< 0.39) | respiración antes o a la vez | 1,654 | 217 | 0.710 [0.671–0.747] | 21.3 % / 16.8 % | +4.6 pp |
| ΔFS | intermedio (0.39–0.70) | solo gastrostomía | 1,652 | 167 | 0.833 [0.797–0.875] | 11.7 % / 12.3 % | -0.7 pp |
| ΔFS | intermedio (0.39–0.70) | solo VNI | 1,652 | 324 | 0.685 [0.648–0.719] | 23.8 % / 25.1 % | -1.3 pp |
| ΔFS | intermedio (0.39–0.70) | respiración antes o a la vez | 1,652 | 350 | 0.678 [0.644–0.715] | 26.6 % / 27.1 % | -0.5 pp |
| ΔFS | rápido (>= 0.70) | solo gastrostomía | 1,658 | 225 | 0.784 [0.747–0.812] | 17.5 % / 17.1 % | +0.4 pp |
| ΔFS | rápido (>= 0.70) | solo VNI | 1,658 | 426 | 0.681 [0.646–0.710] | 31.3 % / 32.5 % | -1.2 pp |
| ΔFS | rápido (>= 0.70) | respiración antes o a la vez | 1,658 | 505 | 0.683 [0.649–0.712] | 36.3 % / 38.6 % | -2.4 pp |
| ΔFS | ausente | solo gastrostomía | 188 | 37 | 0.796 [0.701–0.873] | 18.0 % / 22.3 % | -4.3 pp |
| ΔFS | ausente | solo VNI | 188 | 39 | 0.556 [0.457–0.661] | 21.0 % / 23.7 % | -2.7 pp |
| ΔFS | ausente | respiración antes o a la vez | 188 | 51 | 0.559 [0.457–0.651] | 26.9 % / 31.1 % | -4.2 pp |
| Sexo | mujer | solo gastrostomía | 1,885 | 261 | 0.826 [0.802–0.851] | 15.9 % / 17.6 % | -1.7 pp |
| Sexo | mujer | solo VNI | 1,885 | 327 | 0.703 [0.668–0.734] | 23.0 % / 21.9 % | +1.1 pp |
| Sexo | mujer | respiración antes o a la vez | 1,885 | 378 | 0.709 [0.676–0.739] | 26.5 % / 25.3 % | +1.2 pp |
| Sexo | hombre | solo gastrostomía | 3,267 | 252 | 0.805 [0.772–0.837] | 10.6 % / 9.6 % | +1.0 pp |
| Sexo | hombre | solo VNI | 3,267 | 662 | 0.703 [0.678–0.726] | 25.7 % / 25.5 % | +0.2 pp |
| Sexo | hombre | respiración antes o a la vez | 3,267 | 745 | 0.711 [0.687–0.734] | 28.9 % / 28.9 % | +0.0 pp |
| Edad | < 60 | solo gastrostomía | 2,530 | 203 | 0.804 [0.764–0.837] | 10.7 % / 10.2 % | +0.5 pp |
| Edad | < 60 | solo VNI | 2,530 | 419 | 0.713 [0.682–0.740] | 21.5 % / 20.9 % | +0.6 pp |
| Edad | < 60 | respiración antes o a la vez | 2,530 | 465 | 0.715 [0.686–0.740] | 24.2 % / 23.3 % | +0.9 pp |
| Edad | >= 60 | solo gastrostomía | 1,921 | 227 | 0.838 [0.808–0.866] | 14.7 % / 15.1 % | -0.4 pp |
| Edad | >= 60 | solo VNI | 1,921 | 388 | 0.694 [0.666–0.724] | 27.8 % / 25.8 % | +2.1 pp |
| Edad | >= 60 | respiración antes o a la vez | 1,921 | 453 | 0.696 [0.668–0.725] | 32.2 % / 30.1 % | +2.1 pp |
| Edad | ausente | solo gastrostomía | 701 | 83 | 0.823 [0.775–0.866] | 13.3 % / 13.7 % | -0.5 pp |
| Edad | ausente | solo VNI | 701 | 182 | 0.691 [0.638–0.736] | 27.9 % / 30.4 % | -2.6 pp |
| Edad | ausente | respiración antes o a la vez | 701 | 205 | 0.725 [0.677–0.768] | 30.8 % / 34.3 % | -3.5 pp |
| Capacidad vital | FVC | solo gastrostomía | 1,606 | 172 | 0.804 [0.765–0.841] | 13.4 % / 13.2 % | +0.2 pp |
| Capacidad vital | FVC | solo VNI | 1,606 | 325 | 0.702 [0.668–0.731] | 24.6 % / 25.5 % | -0.9 pp |
| Capacidad vital | FVC | respiración antes o a la vez | 1,606 | 368 | 0.706 [0.673–0.733] | 27.2 % / 28.8 % | -1.6 pp |
| Capacidad vital | SVC | solo gastrostomía | 2,235 | 198 | 0.833 [0.802–0.861] | 11.1 % / 11.6 % | -0.5 pp |
| Capacidad vital | SVC | solo VNI | 2,235 | 444 | 0.711 [0.684–0.741] | 26.6 % / 25.5 % | +1.1 pp |
| Capacidad vital | SVC | respiración antes o a la vez | 2,235 | 502 | 0.720 [0.692–0.747] | 30.5 % / 29.2 % | +1.3 pp |
| Capacidad vital | ausente | solo gastrostomía | 1,311 | 143 | 0.833 [0.797–0.868] | 14.0 % / 13.1 % | +0.8 pp |
| Capacidad vital | ausente | solo VNI | 1,311 | 220 | 0.689 [0.650–0.727] | 21.7 % / 20.0 % | +1.7 pp |
| Capacidad vital | ausente | respiración antes o a la vez | 1,311 | 253 | 0.699 [0.663–0.738] | 24.9 % / 22.9 % | +2.0 pp |

Gráfico: `results/robustez_subgrupos.png`.

**Subgrupos con error de calibración > 5 puntos:** ninguno.

## Tiempos
| Paso | Segundos |
|---|---|
| A. sensibilidad (CV 5 folds + modelo final + bootstrap) | 16 |
| B. Lizio AF-PM (incl. bootstrap) | 2 |
| C. subgrupos (incl. bootstrap) | 18 |

## Conclusión (en lenguaje sencillo)

**1. Los resultados no dependen de quedarnos solo con los pacientes que tienen la escala
revisada.** Al repetir el modelo con todos los pacientes (también los que solo tienen la escala
antigua, sin preguntas de respiración), los factores que acercan la gastrostomía son los mismos y
con una fuerza muy parecida: cada punto más en la parte bulbar baja el riesgo (OR
0.72 frente a 0.68),
y perder peso, empeorar deprisa (ΔFS) y la edad lo suben (pérdida de peso
1.32 frente a
1.37; ΔFS
1.29 frente a 1.29;
edad 1.17 frente a 1.18).
En los mismos pacientes la capacidad de distinguir quién recibirá gastrostomía en 12 meses es
similar (AUC 0.83 frente a 0.82). Ojo: en este análisis la gastrostomía cuenta
aunque antes haya habido VNI, así que es un desenlace algo distinto y más frecuente; y el ΔFS de
la escala antigua es una aproximación. A 6 meses este modelo simplificado sobreestima un poco
la gastrostomía en esos pacientes (9.2 % predicho frente a 6.9 %).

**2. Frente a la fórmula de Lizio 2026, nuestro modelo ordena a los pacientes igual de bien, pero
acierta mucho mejor la cifra.** Con FVC, los dos distinguen parecido quién recibirá gastrostomía
en 6 meses (AUC 0.80 Lizio, 0.81 nuestro; diferencia
+0.009, IC 95 % -0.014 a +0.032). Pero Lizio predice de
media un 15 % cuando en PRO-ACT ocurre un 6 %: su fórmula
viene de una cohorte clínica donde la mitad de los pacientes (52 %) recibían gastrostomía, mientras
que en PRO-ACT (pacientes de ensayos clínicos, más leves al entrar) la recibe en 6 meses alrededor
de un 6 %. Nuestro modelo predice un 7 %. Con SVC en lugar de FVC nuestro modelo
discrimina algo mejor (diferencia +0.021, IC 95 % +0.002 a
+0.039). Además, el nuestro estima a la vez la VNI y la muerte, que Lizio no
considera. Para usar Lizio en otra población habría que recalibrar su intercepto.

**3. El modelo funciona de forma parecida en todos los grupos de pacientes.**
Ningún subgrupo tiene un error de calibración
de más de 5 puntos a 12 meses. La mayor diferencia está en ΔFS lento (< 0.39)
(respiración antes o a la vez: 21.3 % predicho frente a 16.8 % observado). La
gastrostomía se distingue bien en todos los subgrupos (AUC 0.72–0.84;
el valor más bajo es en inicio bulbar, donde casi todos tienen riesgo alto y es más difícil
ordenarlos), y la VNI algo peor (AUC 0.56–0.71); el peor caso es
cuando falta el ΔFS (pocos pacientes), que en la práctica es cuando falta la fecha de inicio de
síntomas. En la consulta conviene tener siempre la fecha de inicio y una medida reciente de la
capacidad vital.

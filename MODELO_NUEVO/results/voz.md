# Voz (VOC-ALS) como sustituto de la subescala bulbar

Generado por `src/07_voz_features.py`, `src/08_voz_modelo.py` y `src/09_voz_degradacion.py`.

**Datos:** VOC-ALS. Dubbioso R, Spisto M, Verde L, Iuzzolino VV, Senerchia G, Salvatore E, et al., Sannino G. Voice signals database of ALS patients with different dysarthria severity and healthy controls. *Scientific Data*. 2024;11:800. Cita obligatoria según las condiciones de uso del dataset.

**Condiciones de uso:** solo investigación no comercial. No se pueden redistribuir los audios,
los metadatos por participante ni copias procesadas. Por eso las características y los residuos
por persona, y el modelo exportado (`data/processed/modelo_voz.json`), están solo en
`data/processed/` (fuera de git). En `results/` solo hay estadísticos agregados. El modelo de voz
**no se publicará** en la app hasta confirmar con IDIBELL que las condiciones lo permiten.

## 1. Datos y características (`07_voz_features.py`)
- 153 personas con una única sesión cada una: 102 con ELA y
  51 controles sanos (Nápoles, Italia). Grabación con móvil (Samsung
  Galaxy S8+, a unos 20 cm) a **8 kHz**, 16 bits.
- **Vocales y sílabas (con audio):** con Praat (parselmouth; tono de 75 a 500 Hz) se calculan
  F0 media y desviación, jitter local, shimmer local y HNR por tarea. **Coinciden con las que trae
  VOC-ALS:** Spearman entre 0.987 y 1.000, y diferencia
  relativa mediana 1.82e-12 en las 40 combinaciones de tarea y
  característica (`results/voz_concordancia.csv`).
- **Velocidad de sílabas** (/pa/ /ta/ /ka/): se cuentan los tramos sonoros. Es estable con
  distintos parámetros; con los picos de intensidad el mismo audio daba entre 1,7 y 6,6 sílabas/s
  según el ajuste. Medianas: ELA 2.48 sílabas/s, controles
  2.84. Son más bajas que las habituales en diadococinesia (5-7/s), quizá por
  el protocolo de grabación. No hay anotaciones para validarlas, así que deben tomarse como
  aproximadas.
- **Habla conectada (sin audio):** monólogo, lectura y días de la semana solo aparecen como
  características precalculadas en el Excel (F0 media y desviación, HNR, jitter, shimmer). Están
  completas en los 102 de 102 pacientes con ELA. No
  se pueden recalcular ni verificar (no hay audio), pero las de las vocales coinciden exactamente,
  así que es razonable suponer la misma receta.

## 2. Modelo voz → bulbar (`08_voz_modelo.py`)
102 pacientes con ELA; bulbar = habla + salivación + deglución (0-12).
Validación cruzada de 5 folds x 10 repeticiones (por persona). Imputación, estandarización y alfa del ridge se ajustan dentro
de cada fold. Tres conjuntos de variables, definidos antes de ver los resultados (máximo 18):
- **(a) vocal /a/ + /pa-ta-ka/** (9 variables): F0 media y desviación,
  HNR, log jitter y log shimmer de /a/; velocidad de /pa/, /ta/ y /ka/; sexo.
- **(b) habla conectada (monólogo, lectura, días)** (16 variables): las 5 características de
  cada una de las 3 tareas; sexo.
- **(c) todo junto** (18 variables): (a) + desviación de F0,
  HNR y log shimmer de cada tarea conectada.

Mejor conjunto = menor MAE (menor MAE en CV (fijado de antemano)): **(c)**. Ojo: elegir el mejor de tres con la
misma CV es ligeramente optimista.

| Modelo | MAE [IC 95 %] | Spearman [IC 95 %] | Bulbar <= 6: sensibilidad | Bulbar <= 6: especificidad |
|---|---|---|---|---|
| Ridge (a) vocal /a/ + /pa-ta-ka/ | 1.71 [1.47–1.99] | 0.30 [0.11–0.47] | 0.00 [0.00–0.30] | 1.00 [0.96–1.00] |
| Ridge (b) habla conectada (monólogo, lectura, días) | 1.74 [1.50–2.01] | 0.37 [0.19–0.53] | 0.00 [0.00–0.30] | 0.99 [0.94–1.00] |
| Ridge (c) todo junto | 1.68 [1.43–1.93] | 0.39 [0.20–0.55] | 0.00 [0.00–0.30] | 1.00 [0.96–1.00] |
| Random forest (a) (comparación) | 1.76 [1.50–2.02] | 0.23 [0.05–0.41] | 0.00 [0.00–0.30] | 1.00 [0.96–1.00] |
| Predecir siempre la media de train | 1.88 [1.64–2.15] | no aplica | 0.00 [0.00–0.30] | 1.00 [0.96–1.00] |

Error por tramo de bulbar real, ridge (c) (sesgo = predicho − real):

| Tramo | Pacientes | MAE | Sesgo medio | DE del residuo (por repetición) |
|---|---|---|---|---|
| <= 8 | 26 | 2.95 | +2.95 | 1.42 |
| 9-11 | 35 | 0.78 | -0.28 | 0.98 |
| 12 | 41 | 1.63 | -1.63 | 0.92 |

Coeficientes estandarizados del ridge (c) con todos los pacientes (alfa = 62):
meanF0Hz_A -0.20, stdevF0Hz_A -0.04, HNR_A +0.12, log_jitter_A -0.18, log_shimmer_A -0.17, rate_PA +0.16, rate_TA +0.16, rate_KA +0.20, sexo_mujer +0.25, stdevF0Hz_monologue -0.01, HNR_monologue +0.13, log_shimmer_monologue +0.28, stdevF0Hz_reading +0.07, HNR_reading -0.08, log_shimmer_reading +0.04, stdevF0Hz_weekdays -0.32, HNR_weekdays -0.01, log_shimmer_weekdays +0.34.

**El modelo apenas ha visto el rango en el que se decide la gastrostomía.** Solo
9 de los 102 pacientes tienen bulbar <= 6, y 41 tienen el máximo
(12). Ningún conjunto de variables reconoce a esos pacientes: con el mejor, sensibilidad
0% (IC 95 % 0%–30%).
Las predicciones se comprimen hacia la media: sobreestima unos
3 puntos a los pacientes con bulbar <= 8 y subestima
unos 1.6 a los que tienen 12. Gráfico agregado, un panel
por conjunto: `results/voz_real_vs_predicho.png`.

## 3. Degradación del modelo landmark (`09_voz_degradacion.py`)
Modelo landmark principal, mismos 5 folds que `03`, landmark = primera visita (5,152
pacientes de PRO-ACT). En test, la bulbar del landmark se sustituye por bulbar real + un residuo
del modelo de voz (recortado a 0-12), con 20 repeticiones. Análisis principal: residuo del
tramo de bulbar real correspondiente (12, 9-11, <= 8), con el mejor conjunto (c).
Comparaciones: conjunto (a) por tramo y conjunto (a) con todos los residuos juntos.

La pendiente bulbar previa y el ΔFS se mantienen reales. Con la bulbar real se reproducen
exactamente las predicciones de `03` (comprobado). Cada celda: AUC [intervalo 2,5-97,5 % entre
repeticiones] (cambio frente a real) · predicho / observado (Aalen-Johansen) · error de
calibración por deciles.

| Horizonte | Causa | Bulbar real (ALSFRS-R) | Voz (c) todo junto, por tramo | Voz (a) vocal /a/ + /pa-ta-ka/, por tramo | Voz (a), todos los residuos |
|---|---|---|---|---|---|
| 6 m | solo gastrostomia | 0.843 · 5.8 % / 5.2 % · 0.8 pp | 0.698 [0.684–0.715] (-0.145) · 5.0 % / 5.2 % · 0.8 pp | 0.691 [0.671–0.704] (-0.152) · 4.9 % / 5.2 % · 1.0 pp | 0.790 [0.778–0.815] (-0.053) · 7.2 % / 5.2 % · 2.2 pp |
| 6 m | respiracion antes o a la vez | 0.721 · 13.6 % / 11.7 % · 1.9 pp | 0.723 [0.721–0.725] (+0.002) · 13.5 % / 11.7 % · 2.3 pp | 0.724 [0.722–0.726] (+0.003) · 13.5 % / 11.7 % · 2.3 pp | 0.720 [0.716–0.725] (-0.001) · 13.2 % / 11.7 % · 1.8 pp |
| 12 m | solo gastrostomia | 0.824 · 12.6 % / 12.4 % · 2.0 pp | 0.682 [0.664–0.695] (-0.143) · 11.9 % / 12.4 % · 1.7 pp | 0.674 [0.659–0.688] (-0.150) · 11.7 % / 12.4 % · 1.9 pp | 0.766 [0.755–0.779] (-0.059) · 15.1 % / 12.4 % · 3.1 pp |
| 12 m | respiracion antes o a la vez | 0.712 · 28.0 % / 27.4 % · 3.0 pp | 0.697 [0.694–0.699] (-0.015) · 28.0 % / 27.4 % · 3.2 pp | 0.698 [0.696–0.701] (-0.014) · 28.1 % / 27.4 % · 3.4 pp | 0.705 [0.701–0.709] (-0.007) · 27.1 % / 27.4 % · 2.9 pp |

Gráfico: `results/voz_degradacion.png`.

## 4. Comparación de los tres conjuntos de variables
Gastrostomía y respiración a 12 meses con la bulbar estimada por la voz (residuos por tramo).
Con la bulbar real del ALSFRS-R: AUC de solo gastrostomía **0.824**; de respiración antes o
a la vez **0.712**.

| Conjunto | Variables | MAE [IC 95 %] | Spearman | Sensibilidad bulbar <= 6 | AUC solo gastrostomía, 12 m [intervalo] | AUC respiración antes o a la vez, 12 m |
|---|---|---|---|---|---|---|
| (a) vocal /a/ + /pa-ta-ka/ | 9 | 1.71 [1.47–1.99] | 0.30 | 0% (con predicción <= 6: 0) | 0.674 [0.659–0.688] | 0.698 |
| (b) habla conectada (monólogo, lectura, días) | 16 | 1.74 [1.50–2.01] | 0.37 | 0% (con predicción <= 6: 1) | 0.672 [0.657–0.687] | 0.697 |
| (c) todo junto **(mejor)** | 18 | 1.68 [1.43–1.93] | 0.39 | 0% (con predicción <= 6: 0) | 0.682 [0.664–0.695] | 0.697 |

## Conclusión (en lenguaje sencillo)
- **¿Ayuda el habla conectada?** Poco. Añadir el monólogo, la lectura y los días de la semana a
  las vocales y sílabas mejora algo el orden de los pacientes (Spearman 0.30 →
  0.39), pero apenas el error (MAE 1.71 → 1.68; los
  intervalos se solapan casi del todo). Con la bulbar estimada por el mejor modelo de voz, el AUC
  de gastrostomía a 12 meses es 0.68, frente a 0.67 solo con vocales y
  sílabas (+0.01) y 0.82 con la bulbar real.
- **¿Cuánto se pierde?** Si en lugar de las tres preguntas bulbares del ALSFRS-R se usa la voz, el
  modelo distingue bastante peor quién recibirá la
  gastrostomía en 12 meses (0.82 → 0.68). La calibración apenas cambia
  (11.9 % predicho frente a 12.4 % observado): el modelo sigue
  acertando la cifra media, pero ordena peor a los pacientes. Para "respiración antes o a la vez"
  casi no cambia (0.71 → 0.70), porque esa predicción depende menos de la bulbar.
- **Por qué:** con los datos de VOC-ALS, la voz acierta razonablemente con afectación leve
  (bulbar 9-11: error medio 0.8 puntos), pero tira todas las
  predicciones hacia el centro y no reconoce a los pacientes con la bulbar muy afectada
  (bulbar <= 6), que es justo donde se decide la gastrostomía. Con solo 9 pacientes
  así ningún conjunto de variables lo aprende: el límite parece estar más en la muestra que en
  las variables.
- **¿Para qué sirve hoy?** No sirve para sustituir al ALSFRS-R en consulta. Podría servir entre
  visitas como señal de alarma (si la voz empeora, adelantar la visita), pero eso aún no está
  demostrado: VOC-ALS tiene una sola grabación por persona. Para que sea útil para decidir, hacen
  falta más pacientes con afectación bulbar, grabaciones repetidas en el tiempo de la misma
  persona y mejor audio.

## Limitaciones
- **Muestra pequeña:** 102 pacientes con ELA y solo 9 con
  bulbar <= 6. Intervalos de confianza amplios; elegir el mejor de tres conjuntos con la misma CV
  es ligeramente optimista.
- **Población italiana** de un único centro (Nápoles); la voz depende del idioma (sobre todo el
  habla conectada). PRO-ACT es sobre todo norteamericano.
- **Un solo momento por persona:** no se puede saber si la voz sigue los cambios de la bulbar en
  la misma persona, que es lo que haría falta entre visitas.
- **Grabación con un móvil concreto** en condiciones controladas (silencio, distancia y ángulo
  fijos). En casa y con otros móviles el error será mayor.
- **Audio a 8 kHz:** solo se conservan frecuencias hasta 4 kHz, lo que limita las medidas de
  ruido y articulación (HNR, consonantes). La velocidad de sílabas no está validada con
  anotaciones. Las características de habla conectada no se pueden recalcular (no hay audio).
- **Sin validación externa** del modelo de voz.
- La degradación supone que el error de la voz en VOC-ALS se traslada tal cual a PRO-ACT. Además,
  no se actualizan con la voz el ΔFS ni la pendiente bulbar, así que la pérdida real podría ser
  mayor.

_Tiempo de `09_voz_degradacion.py`: 79 s._

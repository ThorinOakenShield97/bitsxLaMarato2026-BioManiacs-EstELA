# bitsxLaMarató 2026 – Reto 1 ELA (IDIBELL)
 
Contexto único del proyecto para cualquier agente (Claude Code, Codex) y para el equipo.
Si algo de aquí contradice otro archivo, manda este.
 
## Objetivo
Predicción dinámica, actualizada en cada visita, de gastrostomía, ventilación no invasiva (VNI)
y muerte como riesgos competitivos en ELA, para responder: ¿la respiración se deteriorará antes
que la nutrición? (si es así, conviene adelantar la gastrostomía).
Lo que más importa es ENTENDER y EXPLICAR el modelo (neurólogo, paciente, familia), no maximizar
la métrica. No se copia el modelo de Lizio 2026; solo se usa como referencia.
 
## Datos (FUERA del repo; nunca copiarlos dentro ni subirlos)
- PRO-ACT: ../Datasets/2026_07_28_PROACT_ALL_FORMS/F_PROACT_*.csv
- VOC-ALS (voz): ../Datasets/ (zip)
- ASSESS ALL ALS (validación externa, Synapse syn78805407): pendiente de descargar.
- Salidas intermedias: data/processed/ (ignorado por git). Resultados agregados: results/.
- El tiempo en PRO-ACT son días desde la entrada al ensayo (columnas *_Delta). No hay fechas.
- Al explorar, leer solo cabeceras y muestras pequeñas; no volcar tablas enteras.
 
## Archivos de PRO-ACT y columnas (todo viene como texto; "" = NaN)
- F_PROACT_ALSFRS.csv: subject_id, Q1_Speech, Q2_Salivation, Q3_Swallowing, Q4_Handwriting,
  Q5a_Cutting_without_Gastrostomy, Q5b_Cutting_with_Gastrostomy, Q6..Q9, Q10_Respiratory
  (solo ALSFRS original), R_1_Dyspnea, R_2_Orthopnea, R_3_Respiratory_Insufficiency,
  ALSFRS_Delta, ALSFRS_Total, ALSFRS_R_Total (son columnas distintas; el revisado está menos completo).
- F_PROACT_FVC.csv: pct_of_Normal_Trial_1..3, Subject_Liters_Trial_1..3, Forced_Vital_Capacity_Delta.
- F_PROACT_SVC.csv: pct_of_Normal_Trial_1..3, Slow_vital_Capacity_Delta.
- F_PROACT_VITALSIGNS.csv: Weight, Weight_Units, Height, Height_Units, Vital_Signs_Delta
  (también Baseline_Weight, Endpoint_Weight).
- F_PROACT_ALSHISTORY.csv: Site_of_Onset ("Onset: Bulbar", "Onset: Limb", ...), columnas
  Site_of_Onset___*, Onset_Delta, Diagnosis_Delta (días, negativos). Disease_Duration está VACÍO.
  Puede haber varias filas por paciente.
- F_PROACT_DEMOGRAPHICS.csv: Age, Sex.
- F_PROACT_DEATHDATA.csv: Subject_Died, Death_Days.
- F_PROACT_ADVERSEEVENTS.csv: incluye "Gastrostomy tube insertion" (ver hallazgos).
 
## Hallazgos de la exploración
- ALSFRS: 85.096 registros, 9.751 pacientes; 6.144 con ALSFRS-R (ítem 12). Visitas cada ~31 días
  (60 % ~1 mes), mediana 8 visitas, seguimiento mediano 307 días (P25 181, P75 429).
- FVC: ~8.500 pacientes, cada ~42 días; P25 del seguimiento 14 días (muchos solo tienen basal).
  El % previsto está menos completo que los litros.
- SVC: 3.032 pacientes, medidas muy frecuentes.
- Peso: ~9.600–10.100 pacientes, cada ~33 días; 16.335 medidas de peso SIN unidades.
- DEATHDATA: Death_Days en 3.868 registros.
- ADVERSEEVENTS: 246 registros de "Gastrostomy tube insertion" en 236 pacientes (243 con tiempo).
  Registro incompleto: la ausencia de fila no implica ausencia de gastrostomía. NO es desenlace;
  se usa para VALIDAR la etiqueta basada en el ALSFRS. No hay etiqueta sistemática de VNI/BiPAP
  (sí fallo respiratorio y traqueostomía).
 
## Definiciones de eventos (slides oficiales del reto)
- Gastrostomía: Q3_Swallowing <= 1, o Q5b_Cutting_with_Gastrostomy informado.
- VNI: R_3_Respiratory_Insufficiency <= 3 (0 = ventilación invasiva). Solo existe en ALSFRS-R.
- Muerte: Subject_Died == "Yes" con Death_Days.
- El evento ocurre entre dos visitas (censura por intervalos).
- Son tratamientos recibidos, no necesidad clínica: decirlo explícitamente.
 
## Modelo
- PRINCIPAL: super-landmarking en tiempo discreto con riesgos competitivos (src/02_tabla_landmarks.py,
  src/03_modelo_landmark.py). Cada visita sin evento previo es un landmark t0; filas s = 1..12 meses,
  intervalo (t0 + 30.44·(s-1), t0 + 30.44·s], hasta el primer evento o la censura; covariables
  congeladas en t0 (pendientes hasta t0). Regresión logística multinomial (MNLogit) con errores
  estándar agrupados por subject_id.
- Salida por intervalo de 1 mes: 0 sin evento, 1 solo gastrostomía, 2 solo VNI,
  3 ambos en el mismo intervalo, 4 muerte.
- Salidas por paciente y visita: incidencia acumulada a 3, 6 y 12 meses de cada evento;
  P(respiración antes o a la vez que nutrición) = P(solo VNI) + P(ambos);
  P(nutrición primero) = P(solo gastrostomía).
- Predictores (pocos e interpretables): subescala bulbar (Q1+Q2+Q3), subescala respiratoria
  (R1+R2+R3), capacidad vital % (+ vc_tipo), % cambio de peso, ΔFS, pendientes previas de bulbar y
  capacidad vital, edad, sexo, inicio bulbar (bulbar / no_bulbar / desconocido), meses desde el
  inicio de síntomas, y horizonte s (lineal + cuadrático). NO se usa el mes desde la entrada al
  ensayo (referencia arbitraria de PRO-ACT que no existe en consulta ni en ASSESS ALL ALS).
- COMPARACIÓN (no para predecir): modelo mensual persona-mes con covariables actualizadas
  (src/02_tabla_persona_mes.py, src/03_modelo_multinomial.py); con covariables congeladas
  infraestima el riesgo a 6-12 meses (results/calibracion_modelo_mensual.png).
- Extra opcional: segundo modelo para el evento siguiente (gastrostomía → VNI, VNI → gastrostomía).
 
## Decisiones (no cambiar sin preguntar al equipo)
1. Intervalo de 1 mes (permite cualquier horizonte; 4/8/12 meses para ASSESS ALL ALS).
2. Horizonte principal 6 meses; secundario 12 meses; no más de 12.
3. Muestra principal: pacientes con ALSFRS-R. Sensibilidad solo-gastrostomía con todos.
4. Capacidad vital = máximo de pct_of_Normal_Trial_1..3 de FVC; si no hay, de SVC
   (columna vc_tipo). Último valor como mucho 90 días antes. Peso: como mucho 60 días antes.
5. Valores ausentes: NaN más columna indicadora; no eliminar filas.
6. Tiempo cero = entrada al ensayo (Delta = 0). Meses = días / 30.44.
7. Muerte cuenta como evento si ocurre como mucho 1 mes después de la última visita ALSFRS
   sin evento previo; si no, censura en la última visita.
8. Excluir pacientes con gastrostomía o VNI en la primera visita, o con una sola visita.
9. Gastrostomía y VNI en la misma visita → categoría propia "ambos".
10. Peso: % de cambio respecto a la primera medida del paciente (invariante a la unidad si es
    consistente); sin unidad → unidad del resto de medidas del paciente; saltos > ±30 % entre
    medidas consecutivas = sospechosos, no usar. IMC solo con unidades fiables.
11. Duración desde el inicio a partir de Onset_Delta; no plausible si > 0 o < -3650 días.
12. Validar la etiqueta de gastrostomía contra "Gastrostomy tube insertion" de eventos adversos.
 
## Reglas metodológicas (obligatorias)
- Partición train/test SIEMPRE por subject_id, nunca por visita.
- Nada del futuro: en cada momento solo datos de visitas anteriores o iguales.
- Los ítems que definen un evento (Q3, Q5a/Q5b, R_3) no entran como predictores en forma de
  "evento ya ocurrido"; las subescalas previas al evento sí.
- No tratar la muerte como censura; no eliminar censurados ni etiquetarlos como "sin evento".
- Reportar discriminación (AUC dependiente del tiempo) y calibración a 6 y 12 meses.
- Si un AUC sale > 0,95, buscar una fuga de información antes de celebrarlo.
- Diagrama de flujo de pacientes (TRIPOD) en docs/.
 
## Validación
- Interna: partición por paciente; AUC y calibración a 6 y 12 meses.
- Externa: ASSESS ALL ALS con el modelo ya entrenado, sin reentrenar (VC ≈ SVC; visitas cada 4 meses).
 
## Voz
- VOC-ALS → modelo voz → subescala bulbar (o ítem 3); entrada entre visitas.
- Medir la pérdida de AUC sustituyendo la bulbar real por una con el error del modelo de voz.
 
## Stack y estructura
Python 3: pandas, numpy, pyarrow, statsmodels, scikit-learn, lifelines, matplotlib/plotly, streamlit.
- src/: scripts numerados (00_, 01_, ...). PROACT/ contiene un script previo de un compañero
  (z_build_dataset_and_train.py): se puede reutilizar lo que encaje, pero manda este documento.
- data/processed/: intermedios (no se sube). results/: figuras y tablas agregadas.
- app/: aplicación. docs/: documentación y bibliografía resumida.
 
## Estructura del repo
- Cada modelo vive en su propia carpeta en la raíz, con su src/, data/processed/ (ignorado por
  git: el patrón data/ del .gitignore cubre cualquier carpeta data/), results/, docs/ y README.md:
  - modelo_DAVID_CLAUDE_OPUS/: modelo de David (Claude Code). Modelo landmark (principal) +
    modelo mensual de comparación; orden de ejecución y resultados en su README.md.
  - La carpeta del compañero (Codex), con el mismo esquema (modelo_<NOMBRE>_<AGENTE>/).
- Ningún agente modifica la carpeta de otro modelo. Lo común (este archivo, docs/ con la
  bibliografía y las presentaciones, app/, PROACT/) solo se cambia de forma acordada.
- Este documento sigue mandando para los dos modelos: las decisiones comunes y la sección de
  preparación de datos sirven a ambos. Las rutas que aparecen en la sección Modelo y en las
  decisiones 8–14 (src/0X_*.py, results/..., docs/comprobaciones_etiquetas.md) se refieren a
  modelo_DAVID_CLAUDE_OPUS/.
- Los scripts calculan sus rutas desde su propia ubicación (Path(__file__)); los datos siguen en
  ../Datasets respecto a la raíz del repo (o en PROACT_DATA_DIR).
 
## Decisiones tomadas en la preparación de datos
(src/01_preparar_datos.py; detalle en docs/flujo_pacientes.md y docs/validacion_etiqueta_gastrostomia.md)
1. Pendientes de bulbar y de capacidad vital: regresión lineal (puntos/mes) con las medidas de
   los últimos 6 meses hasta la visita actual (incluida); mínimo 2 medidas y >= 30 días entre la
   primera y la última; si no, NaN con su indicador (pend_*_ausente).
2. Capacidad vital fuera de 10–200 % → NaN (por ensayo, antes de tomar el máximo; 388 valores
   descartados). IMC fuera de 12–60 → NaN (57 visitas).
3. "Limb and Bulbar" cuenta como inicio bulbar.
4. Muestra de sensibilidad (solo gastrostomía, todos los pacientes): solo se excluye a quien
   tiene gastrostomía en la primera visita (no VNI); vni_basal (0/1) como variable
   (0 también si la primera visita no tiene ALSFRS-R y no se puede observar).
5. ALSFRS_R_Total: si falta y están los 12 ítems, se calcula (columna alsfrs_r_total_calculado).
- Validación de la etiqueta de gastrostomía contra "Gastrostomy tube insertion" (219 pacientes
  validables): la regla del ALSFRS detecta el 84,5 % (94,2 % entre quienes tienen alguna visita
  ALSFRS posterior a la inserción); retraso mediano de 20 días respecto al evento adverso
  (P25 8, P75 42); 16 se detectan antes y 169 después. La etiqueta llega algo tarde pero es
  sensible: el evento se sitúa entre dos visitas (censura por intervalos).
6. vni_basal = NaN cuando no es observable (primera visita sin R_3), con vni_basal_observada (0/1).
7. Inicio bulbar desconocido = categoría propia "desconocido" (inicio_bulbar: bulbar / no_bulbar /
   desconocido), no NaN.
8. Persona-mes (src/02): mes k = [30.44·k, 30.44·(k+1)). Covariables: en el mes basal, la visita
   basal; para k >= 1, la última visita con Delta ESTRICTAMENTE < 30.44·k (nunca la visita del
   evento). covariables_antiguas = visita usada > 90 días antes del inicio del intervalo.
9. Modelo (src/03): MNLogit con variables en unidades clínicas (sin estandarizar); OR por 1 punto
   de bulbar/respiratoria, 10 % de capacidad vital, 5 % de pérdida de peso, 10 años de edad,
   0,5 puntos/mes de ΔFS y 1 unidad/mes en las pendientes. Partición 80/20 por paciente
   (semilla 42); imputación con medianas de train + indicador. Resultado principal con
   landmark = primera visita; landmark = todas las visitas solo como complemento (varias filas
   por paciente).
- Limitaciones a declarar: (a) covariables congeladas en el landmark: la predicción a varios
  meses no usa la evolución posterior; en test el modelo está bien calibrado mes a mes con
  covariables actualizadas, pero con covariables congeladas infraestima el riesgo a 6–12 meses
  (p. ej. solo VNI a 12 meses: 15 % predicho frente a 25 % observado); (b) el mes de la censura
  se observa solo en parte y entra con y = 0; (c) el evento se fecha en la visita en que se
  detecta (retraso mediano ~20 días según la validación de la etiqueta).
10. Modelo principal = landmark (ver sección Modelo); el mensual queda solo como comparación.
    Evaluación con validación cruzada de 5 folds agrupada por subject_id (semilla 42, mismos folds
    para los dos modelos), AUC con IC 95 % por bootstrap de pacientes (500 réplicas) y calibración
    frente a Aalen-Johansen. Landmark principal = primera visita; todas las visitas como complemento.
11. Forma del horizonte s: lineal + cuadrático (elegida por calibración en CV frente a tramos
    1-2/3-6/7-12: error medio 1,37 vs 1,48 pp en primera visita; AUC iguales).
12. Indicadores de ausente solo si hay >= 1 % de ausentes en train (con menos, separación perfecta
    y MNLogit no converge: solo imputación con la mediana). Indicadores casi idénticos (> 99,5 %
    de coincidencia) se fusionan: meses_desde_inicio_ausente ≈ dfs_ausente (se usa dfs_ausente).
13. Comprobaciones de etiquetas (docs/comprobaciones_etiquetas.md): R_3 = 4 en todos los
    landmarks (ninguno sin ítems respiratorios); estado absorbente (rebotes tras el evento en
    ~14-15 % de los pacientes, se ignoran); la ventana de muerte cambia mucho el nº de muertes
    (30 días: 145; 60: 230; 90: 276): pendiente decidir un análisis de sensibilidad.
- Resultado (CV, landmark = primera visita, 12 meses): predicho/observado solo VNI 24,7/24,1 %
  (mensual congelado 16,4 %), solo gastrostomía 12,6/12,4 % (mensual 5,7 %); AUC 0,82 gastrostomía,
  0,71 VNI, 0,71 respiración antes o a la vez.
14. Ventana de muerte (decisión 7): se mantiene 30 días como principal. Sensibilidad con 60 y 90
    días (src/04_sensibilidad_ventana_muerte.py, misma CV y folds): gastrostomía y VNI cambian
    <= 1,3 puntos (AUC × 100 y riesgo predicho/observado); solo cambia la muerte como primer evento
    (12 meses: 2,8 % observada con 30 días → 5,6 % con 90), que en el modelo principal es una
    estimación baja. Interpretación: el OR < 1 del inicio bulbar para muerte es efecto de riesgos
    competitivos (gastrostomía antes), no protección.
15. Robustez (modelo_DAVID_CLAUDE_OPUS/src/05_robustez.py; resultados en results/robustez.md), mismos
    folds y mismo código de evaluación que el modelo principal:
    - Sensibilidad solo gastrostomía (8.892 pacientes): landmark con 3 salidas (sin evento,
      gastrostomía, muerte; la VNI no es evento), sin subescala respiratoria, con escala_original
      (0/1) y vni_basal. escala_original coincide al 100 % con "VNI basal no observada" (cada
      paciente usa una sola escala): un solo indicador; vni_basal = 0 si no se observa.
    - ΔFS en la escala original = (40 − ALSFRS_Total) / meses desde el inicio × 48/40
      (APROXIMACIÓN). No plausible (NaN + indicador) si ALSFRS_Total fuera de 0-40, < 1 mes desde
      el inicio o > máximo del ΔFS con ALSFRS-R (5,85): 16 visitas. Sin esta regla el ΔFS llegaba
      a 73 puntos/mes y aplanaba su OR (1,03 en vez de 1,29).
    - En ese modelo, indicador de ausente solo si >= 1 % de ausentes y >= 5 eventos de cada tipo
      entre los ausentes (bulbar ausente: 1 gastrostomía, 0 muertes → separación), y fusión de
      indicadores con > 98 % de coincidencia (dfs ~ meses desde el inicio).
    - Resultado: mismas asociaciones para gastrostomía (bulbar 0,72 vs 0,68; ΔFS 1,29 vs 1,29;
      peso 1,32 vs 1,37; edad 1,17 vs 1,18) y AUC similar en los mismos pacientes (12 m: 0,835 vs
      0,819).
16. Lizio 2026 (AF-PM) solo como referencia, sin reentrenar, en la primera visita (FVC%; con solo
    SVC, aparte con SVC% en lugar de FVC%). Gastrostomía (solo o ambos) a 6 meses: AUC similar al
    nuestro (FVC: 0,80 vs 0,81, diferencia no significativa; SVC: +0,021 a favor del nuestro), pero
    AF-PM sobreestima mucho (15 % predicho vs 6 % observado) por venir de una cohorte con 52 % de
    eventos; habría que recalibrar su intercepto.
17. Subgrupos (12 meses, primera visita; inicio, terciles de ΔFS, sexo, edad, vc_tipo): ningún
    subgrupo con |predicho − observado| > 5 puntos. Mayor desviación: ΔFS lento, VNI
    sobreestimada ~4 puntos. AUC de VNI baja (0,56) cuando falta el ΔFS (falta la fecha de inicio).
18. Utilidad clínica (modelo_DAVID_CLAUDE_OPUS/src/06_utilidad_clinica.py; results/utilidad.md):
    curvas de decisión con beneficio neto calculado con la incidencia observada de Aalen-Johansen
    en cada grupo (censura y riesgos competitivos), landmark = primera visita, predicciones fuera
    de fold. "Mejor" = supera a la mejor alternativa (todos, ninguno, regla) en >= 0,005 de
    beneficio neto y con >= 20 eventos en el grupo. Plantear la gastrostomía según P(respiración
    antes o a la vez): útil entre el 12 % y el 50 % a 12 meses y entre el 7 % y el 28 % a 6 meses;
    la regla simple (bulbar <= 6 o capacidad vital < 50 %) apenas aporta porque selecciona a
    pacientes con nutrición primero. A 6 meses P(solo VNI + ambos) = P(respiración antes o a la
    vez): la curva de "derivar a valoración respiratoria" es la misma.
- REQUISITO DE LA APP: si falta el ΔFS (normalmente por falta de fecha de inicio de síntomas),
  mostrar un aviso de que la predicción respiratoria (solo VNI, ambos, respiración antes o a la
  vez) es menos fiable (AUC de VNI a 12 meses 0,56 en ese subgrupo frente a ~0,70). El aviso está
  en modelo_DAVID_CLAUDE_OPUS/results/modelo_coeficientes.json, campo "avisos" (id "sin_dfs").
19. Voz (modelo_DAVID_CLAUDE_OPUS/src/07-09; results/voz.md). VOC-ALS en
    ../Datasets/07Dic2026_Synapse_VOC-ALS_bitsxLaMarató2026/ (o VOC_ALS_DIR). CONDICIONES DE USO:
    solo investigación no comercial; prohibido redistribuir audios, metadatos por participante o
    copias procesadas; citar Dubbioso et al., Scientific Data 2024;11:800. Por eso las
    características y los residuos por persona y modelo_voz.json van SOLO a data/processed/ (fuera de
    git); en results/ solo agregados. El modelo de voz NO se publica en la app hasta confirmar la
    licencia con IDIBELL.
    - Características Praat (75-500 Hz) idénticas a las de VOC-ALS (Spearman >= 0,987). Velocidad
      de sílabas por tramos sonoros (estable; los picos de intensidad dependían de los parámetros);
      ~2,5 sílabas/s, sin validar con anotaciones.
    - Ridge voz → bulbar (102 pacientes con ELA, CV 5x10): MAE 1,71 (media de train 1,88),
      Spearman 0,30; bulbar <= 6: sensibilidad 0/9 (IC 0-30 %). El modelo apenas ha visto el rango
      en el que se decide la gastrostomía.
    - Degradación (landmark, mismos folds, 20 repeticiones; residuos por tramo de bulbar real 12 /
      9-11 / <= 8 como principal): AUC de solo gastrostomía a 12 meses de 0,824 a 0,673 (con todos
      los residuos juntos, 0,763); "respiración antes o a la vez" casi no cambia (0,712 → 0,697).
      La voz no sustituye al ALSFRS-R bulbar; como mucho, señal entre visitas (no demostrado).
20. Voz con habla conectada (monólogo, lectura, días de la semana): solo hay características
    precalculadas en el Excel de VOC-ALS (sin audio), completas en los 102 pacientes con ELA.
    08 compara tres ridge definidos de antemano (imputación, escalado y alfa dentro de cada fold;
    CV 5x10): (a) vocal /a/ + /pa-ta-ka/ (9 variables), (b) habla conectada (16), (c) todo junto
    (18). Mejor = menor MAE (fijado de antemano): (c), MAE 1,68 vs 1,71 (a) y 1,74 (b), Spearman
    0,39 vs 0,30 y 0,37; sensibilidad para bulbar <= 6 = 0/9 en los tres. Degradación por tramo
    con (c): AUC de solo gastrostomía a 12 meses 0,682 (vs 0,674 con a y 0,824 real). El habla
    conectada apenas ayuda; el límite está en los pocos pacientes con bulbar <= 6.
    modelo_voz.json (data/processed/, no publicar) usa ahora el conjunto (c).
21. App (modelo_DAVID_CLAUDE_OPUS/app/): solo lee results/modelo_coeficientes.json y resultados
    agregados; nunca data/processed/. 03 guarda en el JSON "rangos_entrenamiento" (percentiles 1 y
    99 de cada variable continua en los landmarks) para avisar de valores fuera de rango. El motor
    (app/motor.py) reproduce 03 con diferencia < 1e-9 (tests/test_app.py). La entrada
    conversacional (autoinformada) muestra el aviso de que puede diferir del ALSFRS-R del equipo
    clínico. El mensaje de "hablar pronto de la gastrostomía" se basa en P(respiración antes o a la
    vez) = solo VNI + ambos, con umbrales ajustables (20 % y 30 % por defecto). Sin voz, chat ni
    almacenamiento.

## Referencias
- PRO-ACT: Atassi N, Berry J, Shui A, et al. The PRO-ACT database: design, initial analyses, and
  predictive features. Neurology. 2014;83(19):1719-1725.
- Lizio A, Lops J, Farè M, Pezzera S, Piras R, Sideri R, Tornabene D, Lunetta C, Diamanti L,
  Sansone VA, Cerri F. Development and validation of predictive models for 6-month gastrostomy
  timing in amyotrophic lateral sclerosis. BMJ Neurol Open. 2026;8:e001336.
  doi:10.1136/bmjno-2025-001336.
- King's staging: Roche JC, Rojas-Garcia R, Scott KM, et al. A proposed staging system for
  amyotrophic lateral sclerosis. Brain. 2012;135(Pt 3):847-852.
- VOC-ALS: Dubbioso R, Spisto M, Verde L, Iuzzolino VV, Senerchia G, Salvatore E, et al., Sannino G.
  Voice signals database of ALS patients with different dysarthria severity and healthy controls.
  Scientific Data. 2024;11:800.

## Modelo final
Carpeta modelo_FINAL/ (README con el orden de ejecución; detalle en modelo_FINAL/results/modelo_final.md).
- F1. Núcleo = pipeline de modelo_DAVID_CLAUDE_OPUS (landmark multinomial, MNLogit con EE agrupados),
  copiado con rutas relativas a cada script. Datos en ../Datasets/.
- F2. Ablación de variables de zhip para la VNI (bloques y criterio fijados de antemano,
  src/03b_ablacion.py, mismos folds): R1+R2 por separado, pendiente respiratoria 3 meses, ALSFRS-R
  total, fuerza de prensión (último valor <= 90 días, 0-120 kg, indicador) e inicio bulbar × bulbar.
  Se acepta un bloque si el AUC de solo VNI o respiración antes o a la vez mejora >= 0,01 (IC
  pareado > 0) sin bajar la gastrostomía > 0,005, sin subir el error de calibración > 0,5 pp y sin
  subgrupos > 5 pp; evaluado en la primera visita (pendiente respiratoria: todas las visitas).
  Resultado: NINGÚN bloque aceptado (máximo +0,003) → predicciones del modelo final = David.
  Variables quedan calculadas y seleccionables con MODELO_BLOQUES (BLOQUES_FINAL = []).
- F3. Respaldo L2 (de Thorin) si MNLogit no converge, indicado en "metodo_ajuste" del JSON; en esta
  ejecución no se usó. Brier añadido a la comparación con Lizio.
- F4. Evento siguiente: no se ajustan modelos (muertes con la decisión 7: 69 tras gastrostomía y 83
  tras VNI, < 100). Solo incidencia acumulada descriptiva (Aalen-Johansen, muerte como riesgo
  competitivo, no como censura), global y por inicio, en results/evento_siguiente.md y en el JSON
  ("evento_siguiente", solo agregados); la app la muestra como descriptiva.
- F5. Retador: zhip discrimina mejor la VNI (+0,02 a +0,04 de AUC) en la misma población; se
  documenta como precio de la interpretabilidad. Ensemble (media de CIF final + zhip) solo como
  comparación, pendiente: las OOF de zhip se retiraron del repo (commit 517a98d); se regeneran
  fuera del repo y se pasan con ZHIP_OOF a src/11_comparacion_ensemble.py.
- F6. .gitignore: data/, *.parquet, *.pkl, *.npz. Nada por paciente en results/ ni docs/.
- Hipótesis no probadas (para no seleccionar a posteriori): retraso diagnóstico, creatinina,
  capacidad vital basal/mínima, meses desde el diagnóstico y no linealidad explicarían la ventaja
  de zhip en VNI.

## Portal web (fase 0)
- La web (React + TypeScript, Codex) reproduce el modelo final a partir de
  modelo_FINAL/web/model/ (solo lectura para la web), generado por modelo_FINAL/src/export_web.py.
  Especificación definitiva: modelo_FINAL/web/docs/MODEL_SPEC.md v2.0.
- Fuente de verdad = reglas del entrenamiento (01/03). Motor de referencia de la web:
  modelo_FINAL/src/motor_web.py (derivación completa de 01 + diseño/predicción de app/motor.py).
  Reglas fijadas: día 0 = primera visita; registros del mismo día promediados (ALSFRS-R), con las
  marcas de evento ANTES de promediar; aplicabilidad absorbente; capacidad vital = última FVC en
  [t0-90, t0] o, si no, última SVC (intentos fuera de 10-200 % descartados); peso en kg/lb (sin
  unidad -> unidad del paciente), media diaria, saltos > ±30 % frente al último aceptado
  descartados, % de cambio frente al primer aceptado (negativo = pérdida), ventana [t0-60, t0];
  inicio plausible si día_inicio = -meses·30.44 está en [-3650, 0]; ΔFS = (48 - total)/meses solo
  si meses > 0; pendientes MCO con [t0-182.64, t0], >= 2 medidas y >= 30 días; s y s² sin
  centrar; variables en unidades clínicas.
- modelo_web.json v1.0.0 con sha256 (de su JSON canónico sin el campo sha). Golden: 72 pacientes
  SINTÉTICOS (145 visitas que aplican) con todos los intermedios; verificados frente a 03 (< 1e-15)
  y a las funciones de 01; tolerancia de la web 1e-9. resultados/: solo agregados (n >= 20).
  Textos en catalán: pendientes de revisión.
- Limitación conocida del plan B (app Streamlit): no aplica el filtro de saltos de peso, la
  plausibilidad del inicio, el descarte de intentos de capacidad vital, la agregación del mismo
  día ni la aplicabilidad absorbente; con entradas limpias coincide con la web (< 1e-15).
- Validación interna-externa (results/validacion_interna_externa.md) pendiente: se exporta como
  "pendiente": true.
- Sexo y edad: el motor conserva la regla del entrenamiento (sexo ausente -> moda, hombre; edad
  ausente -> mediana + indicador; edad = la de la primera visita, fija), pero la UI de la web los
  exige como obligatorios en la primera visita.
- Las cifras de voz de resultados/voz.json se leen de results/voz_degradacion.json (lo escribe
  09_voz_degradacion.py); export_web.py no contiene cifras escritas a mano.
- Todos los números del motor (umbrales de aplicabilidad Q3/Q5b/R3, ventanas, mínimos, rangos,
  conversión de libras, 30.44, etc.) están como campos explícitos en modelo_web.json -> "parametros"
  (copia de motor_web.PARAMETROS); "reglas" es solo texto. export_web.py falla si el motor usa un
  número fuera de PARAMETROS. La web debe leer los números de "parametros" (p. ej., la ventana de
  las pendientes es 6·30.44 = 182.64000000000001 en coma flotante; usar el valor del JSON).
- Excepción documentada a "solo visitas previas": la unidad de los pesos SIN unidad se deduce con
  toda la historia del paciente (también visitas futuras), como en 01. Solo afecta a la unidad, no
  a los valores; la UI de la web exige la unidad en cada peso.
- Integridad: la web verifica web/model/modelo_web.json.sha256 (sha256 de los BYTES del archivo);
  el campo interno "sha256" es de contenido canónico (Python) y no es reproducible con
  JSON.stringify. web/model/.gitattributes (* -text) evita cambios de fin de línea.

## Validación
(Resultados de la fase final; complementa la sección "Validación" de arriba.)
- Interna-externa en PRO-ACT (modelo_FINAL/src/12_validacion_interna_externa.py;
  results/validacion_interna_externa.md/.json): grupos con regla fijada antes de ver resultados =
  formulario de capacidad vital (solo FVC / solo SVC / ambos / ninguno) × calendario (mensual si la
  mediana entre visitas <= 45 días); grupos con < 300 pacientes o < 20 eventos a 12 m -> "otros"
  (5 grupos: 316-2.633 pacientes). Secundario: versión del ALSFRS (solo R / R y original). Dejar un
  grupo fuera, reentrenar con el resto, evaluar en la primera visita.
  AUC a 12 m: gastrostomía 0.80-0.81, combinado 0.80, I² 0 %; solo VNI 0.68-0.74, combinado 0.70, I² 18 %;
  respiración antes o a la vez 0.66-0.75, combinado 0.70, I² 51 %.
  Conclusión: el ORDEN de riesgo es transportable; la CALIBRACIÓN no (predicho − observado de VNI
  a 12 m entre −14 y +12 puntos según el grupo) -> en un centro nuevo recalibrar al menos el
  intercepto de cada causa. Al excluir el grupo solo SVC (o solo R) MNLogit no converge y se usa
  el respaldo L2 (útil).
- Validación externa federada (modelo_FINAL/validacion_externa/): validar.py lee un CSV largo
  (README en es/en), aplica motor_web.py y devuelve solo agregados (AUC, calibración, incidencia
  predicha/observada), suprimiendo n < 20. Etiqueta principal = regla del ALSFRS-R (como el
  entrenamiento); alternativa = fechas de dispositivos. Aalen-Johansen con lifelines si está
  instalado (igual que la evaluación interna). Datos sintéticos de prueba (crear_sintetico.py).
  Equivalencias con ASSESS ALL ALS según DD_ALLALS_AS_2026_04_22.csv (no copiado al repo); las
  fechas se convierten a días desde la primera ftdat; excluir controles (dsicf = 3). Pendiente de
  confirmar con IDIBELL: código de prtrt para "ventilation" (vacío en el diccionario).
- web/model/resultados/validacion_interna_externa.json ya contiene los resultados (sin "pendiente").
- Recalibración del intercepto (validar.py, por defecto; --sin-recalibrar para omitirla): un δ por
  causa sumado a coeficientes[k]["const"] que iguala la incidencia predicha media y la observada
  (Aalen-Johansen) a 12 meses en el centro; causas con < 20 casos -> δ = 0. Se informa la
  calibración antes/después en la muestra y con validación cruzada en 2 mitades de pacientes; solo
  agregados. En la validación interna-externa (VC): |pred − obs| VNI 12 m 9,5 -> 0,4 pp (peor
  grupo 14,3 -> 0,8), gastrostomía 3,5 -> 1,4; error por grupos de VNI 11,1 -> 5,2 pp; AUC cambia
  <= 0,02. Recomendación: en ASSESS/IDIBELL, informar el modelo tal cual y la versión recalibrada.
- Recalibración por centro en la web (MODEL_SPEC §17): perfil de centro (JSON, esquema en
  web/model/perfiles_centro/esquema_perfil_centro.json) con δ_k por causa sumado a η_k en todos los
  meses (= β0_k + δ_k), sha256 de bytes del modelo, n, eventos a 12 m y calibración antes/después
  (agregada). Lo escribe validacion_externa/validar.py (perfil_centro.json). Rechazo con motivo si:
  sha256 distinto; |δ_k| > 1,5 (población demasiado distinta: recalibrar no basta, habría que
  reentrenar); δ_k != 0 con < 20 eventos; n < 20. motor_web.predecir acepta offsets (None o δ = 0
  -> bit a bit igual que antes). golden_recalibracion/ (12 pacientes × 3 perfiles) y
  perfiles_centro/ (ejemplo SINTÉTICO + ejemplos de rechazo) los genera src/export_recalibracion.py,
  sin tocar modelo_web.json ni golden/. Corrige el nivel, no la pendiente.
- MEJORA PENDIENTE: export_web.py escribe la fecha del día en modelo_web.json -> regenerarlo otro
  día cambia el sha256 e invalida los perfiles de centro. Tomar la fecha de los metadatos del ajuste
  (p. ej. fecha de modelo_coeficientes.json) en vez de la fecha actual. Mientras, no volver a
  ejecutar export_web.py sin necesidad.


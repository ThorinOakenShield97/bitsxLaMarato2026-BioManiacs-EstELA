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
- Riesgos competitivos en tiempo discreto: regresión logística multinomial sobre datos persona-mes.
- Salida por intervalo de 1 mes: 0 sin evento, 1 solo gastrostomía, 2 solo VNI,
  3 ambos en el mismo intervalo, 4 muerte.
- Cada intervalo usa solo la última información disponible al inicio del intervalo.
- Salidas por paciente y visita: incidencia acumulada a 3, 6 y 12 meses de cada evento;
  P(respiración antes o a la vez que nutrición) = P(solo VNI) + P(ambos);
  P(nutrición primero) = P(solo gastrostomía).
- Predictores (pocos e interpretables): subescala bulbar (Q1+Q2+Q3), subescala respiratoria
  (R1+R2+R3), capacidad vital %, % cambio de peso, ΔFS, pendientes previas de bulbar y capacidad
  vital, edad, sexo, inicio bulbar, mes desde la entrada.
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

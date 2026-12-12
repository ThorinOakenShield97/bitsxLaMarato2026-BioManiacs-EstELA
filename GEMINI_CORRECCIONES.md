El plan está muy bien estructurado, tiene un rigor metodológico muy por encima de lo habitual en un hackatón y elige un enfoque (riesgos competitivos en tiempo discreto) perfectamente alineado con la pregunta clínica y la interpretabilidad. Antes de empezar a programar, conviene resolver **dos puntos técnicos críticos** —uno sobre cómo proyectar a 6 y 12 meses sin descalibrar el modelo y otro sobre el reloj temporal— y acotar el alcance para no dispersar al equipo.

## Lo que está especialmente bien resuelto

* **Pregunta clínica y formulación del desenlace:** Plantear el problema como $P(\text{VNI antes o a la vez})$ frente a $P(\text{gastrostomía primero})$ traduce de forma directa la guía EAN 2024 a una salida accionable en consulta, manteniendo un modelo explicable (regresión logística multinomial).
* **Control de sesgos de PRO-ACT:** La partición por `subject_id`, el cálculo del cambio de peso en % respecto a la basal (con filtro de saltos > ±30 % para esquivar unidades faltantes), la validación cruzada de la etiqueta ALSFRS contra `ADVERSEEVENTS` y la alerta de fuga si el AUC supera 0,95 cubren los errores más frecuentes con esta base de datos.
* **Integración de VOC-ALS sin forzar un cruce artificial:** Simular la pérdida de AUC al sustituir la subescala bulbar real por una perturbada con el error del modelo de voz es una solución limpia y honesta cuando ambas cohortes no comparten pacientes.

---

## Puntos técnicos críticos a ajustar

### 1. Proyección a 6 y 12 meses con covariables cambiantes (riesgo de mala calibración)

Si entrenáis un modelo persona-mes clásico donde cada fila usa las covariables actualizadas $X(t)$ para predecir el evento en $(t, t+1]$, surge un problema al predecir en consulta desde una visita $t_0$: **en $t_0$ no conocéis $X(t_0+1), \dots, X(t_0+11)$**. Si congeláis $X(t_0)$ durante los meses siguientes para acumular las probabilidades a 6 o 12 meses, el modelo **infraestimará de forma sistemática el riesgo**, porque aprendió tasas condicionales a un paciente ya deteriorado en el mes $t$, no a sus valores de 5 meses antes.

* **Solución recomendada (*super-landmarking* en tiempo discreto):** Cada visita elegible $t_0$ de un paciente sin eventos previos actúa como un *landmark*. Desde esa visita, generáis hasta 12 filas de horizonte $s = 1, \dots, 12$ manteniendo fijas las covariables observadas en $t_0$ (incluidas las pendientes previas hasta $t_0$) y añadiendo $s$ (p. ej., con *splines* o término lineal + cuadrático) como predictor del riesgo basal del horizonte.
* **Ventaja:** Al combinar los riesgos mensuales predichos para $s = 1..3$, $1..6$ y $1..12$, obtenéis incidencias acumuladas dinámicas **bien calibradas sin necesidad de predecir trayectorias futuras de FVC o peso**, y el manejo de la censura sigue siendo exacto. Solo requiere calcular errores estándar agrupados por `subject_id` (vuestra partición train/test por paciente ya evita fugas en validación).

### 2. Sustituir `mes_desde_entrada` como predictor (Decisión #6)

En PRO-ACT el tiempo cero es la entrada a un ensayo clínico, una referencia arbitraria que no existe en la consulta de IDIBELL ni equivale al inicio de seguimiento en ASSESS ALL ALS. Si el modelo aprende peso predictivo sobre `mes_desde_entrada`, perderá calibración al trasladarlo fuera de PRO-ACT.

* **Ajuste:** Usad **tiempo desde el inicio de síntomas** (calculado a partir de `Onset_Delta`, Decisión #11) junto con $\Delta\text{FS}$ para capturar el momento evolutivo del paciente, y dejad el horizonte $s$ desde la visita actual como eje temporal del modelo discreto.

### 3. Comportamiento real de `Q3` y `R_3` dentro de las subescalas

* **Sobre `R_3`:** En la muestra en riesgo (pacientes que todavía no han alcanzado VNI, es decir, `R_3 > 3`), `R_3` vale **4 en el 100 % de las observaciones**. En la práctica, la subescala respiratoria previa al evento solo varía por `R1 + R2` (lo cual elimina el riesgo de fuga directa por `R_3`, pero conviene verificar con un `assert` que no se cuele ningún `R_3 <= 3` como predictor).
* **Sobre `Q3` y estados absorbentes:** Los pacientes en riesgo tienen `Q3` en `{2, 3, 4}`. Estar en `Q3 = 2` sitúa al paciente a un solo punto de cruzar el evento (`Q3 <= 1`), lo cual es clínicamente legítimo pero puede dominar las predicciones a corto plazo si hay ruido de medición. Dejad definida por escrito la regla de **estado absorbente** (primera visita que cumple criterio = evento, ignorando posibles rebotes posteriores de `Q3 = 1` a `2`) y comprobad en la EDA qué proporción de casos cumple `Q3 <= 1` sin `Q5b` informado y viceversa.

### 4. Ventana de muerte a 1 mes tras la última visita (Decisión #7)

El razonamiento detrás del límite de 1 mes es sólido (evitar asignar "muerte sin evento previo" cuando pudo haber una gastrostomía o VNI no registrada en un hueco largo). Sin embargo, en ELA es habitual que el paciente deje de acudir a visitas precisamente por deterioro rápido y fallezca a los 45–60 días; censurarlo a los 30 días convierte muertes aceleradas en censura informativa e infraestima la mortalidad competitiva.

* **Ajuste:** Antes de fijar el umbral en 30 días, inspeccionad en la EDA el histograma de `Death_Days - última_visita_ALSFRS` y comparad el impacto de usar 1 mes frente a 2–3 meses como análisis de sensibilidad.

### 5. Imputación con indicador de ausencia (Decisión #5)

`statsmodels` y `scikit-learn` no aceptan `NaN` directamente en regresión logística: tendréis que imputar un valor (por ejemplo, la mediana calculada **solo en train**) además de añadir la bandera de ausencia. En ELA, la ausencia de FVC no suele ser aleatoria (pacientes con debilidad bulbar que no sellan la boquilla o con disnea severa): revisar el coeficiente de `vc_missing` puede dar una señal clínica real que merece explicarse al neurólogo.

---

## Ajustes específicos para ASSESS ALL ALS y comparativa con Lizio 2026

* **Homogeneizar las pendientes entre frecuencias de visita:** PRO-ACT tiene visitas ~mensuales y ASSESS ALL ALS cada 4 meses. Calculad siempre las pendientes en **unidades por mes** sobre una ventana temporal comparable (p. ej., regresión lineal de las visitas en los últimos 4–6 meses, o variación respecto a la visita de hace ~3–4 meses) y definid qué valor toman en la primera visita del paciente (por ejemplo, imputar con la pendiente media o usar un indicador `sin_pendiente_previa`).
* **Empates en "ambos" con visitas cada 4 meses:** Al espaciar las visitas a 4 meses en ASSESS ALL ALS, es más probable que un paciente cruce los umbrales de gastrostomía y VNI en el mismo intervalo, inflando la categoría `3 (ambos)`. Al validar externamente, evaluad las incidencias acumuladas a **8 y 12 meses** y priorizad la métrica agregada $P(\text{VNI}) + P(\text{ambos})$, que es mucho más robusta a la frecuencia de visitas.
* **Usar Lizio 2026 (AF-PM) como *baseline* cuantitativo:** Tenéis la ecuación exacta de AF-PM (`edad`, `bulbar`, `FVC%`). Evaluar directamente esa fórmula sobre vuestro conjunto de *test* para gastrostomía a 6 meses os dará una línea base impecable para mostrar en la presentación qué aporta vuestro modelo frente al estado del arte (riesgo competitivo de VNI/muerte y actualización dinámica).

---

## Priorización de alcance para el hackatón

El plan cubre mucho terreno para un formato hackatón, y la propia organización ha subrayado que la claridad clínica y visual pesa más que la complejidad del modelado. Conviene dividir el trabajo en tres capas estrictas:

| Prioridad | Entregables | Objetivo |
| --- | --- | --- |
| **1. Núcleo imprescindible** | ETL reproducible de PRO-ACT + diagrama TRIPOD + validación PEG vs. `ADVERSEEVENTS` + modelo multinomial dinámico (*super-landmarking*) + calibración y AUC a 6/12m + interfaz Streamlit clara por paciente | Tener un sistema end-to-end riguroso, explicable y sin fugas desde el primer día |
| **2. Diferenciador de alto impacto** | Comparativa contra fórmula AF-PM de Lizio 2026 + experimento de degradación de AUC con el error del modelo de voz (VOC-ALS) + sensibilidad solo-gastrostomía con toda la cohorte ALSFRS | Demostrar valor clínico añadido e integrar la modalidad de voz sin bloquear el núcleo |
| **3. Extra si sobra tiempo** | Validación externa en ASSESS ALL ALS (dependiente de descarga de Synapse) + segundo modelo de transición (PEG → VNI / VNI → PEG) | Refuerzo de generalización sin poner en riesgo la demo final |

Con esta priorización y corrigiendo el diseño del horizonte dinámico (*super-landmarking* + tiempo desde inicio en lugar de tiempo desde entrada al ensayo), el proyecto queda muy bien blindado frente a las críticas metodológicas que suele hacer un jurado clínico.
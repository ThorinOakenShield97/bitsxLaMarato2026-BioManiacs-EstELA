# Compatibilidad entre PRO-ACT y VOC-ALS

## Conclusión ejecutiva

VOC-ALS **no permite validar externamente las predicciones temporales actuales** del modelo. Publica una evaluación clínica y una sesión de voz por participante, pero no una serie de visitas con fechas de inicio de gastrostomía, VNI o muerte y seguimiento hasta un horizonte. Sí permite explorar si las medidas acústicas de voz se relacionan con el estado bulbar observado en esa sesión. Esto sería un análisis transversal exploratorio, no una validación del pronóstico.

La descripción publicada informa de 153 participantes (102 personas con ELA y 51 controles), reclutados en un centro italiano; los datos incluyen variables clínicas, 40 características acústicas por participante y cuestionario de disartria. El acceso a los ficheros es mediante Synapse con perfil de usuario registrado. La recogida descrita es de una sesión y el artículo indica que una cohorte longitudinal de voz sería trabajo futuro. [Artículo y descripción del conjunto VOC-ALS](https://pmc.ncbi.nlm.nih.gov/articles/PMC11271596/).

## Tabla de compatibilidad

| Dominio / variable | Modelo PRO-ACT en MODELO_NUEVO | VOC-ALS | Compatibilidad y uso posible |
|---|---|---|---|
| Edad | `edad`, disponible por visita/landmark | `age`, años | **Alta** en unidad; comprobar fecha de referencia y rango antes de comparar. |
| Sexo | `sexo_mujer` | `sex` (M/F) | **Alta**, tras armonizar codificación. |
| Inicio bulbar | `inicio_bulbar` (bulbar/no bulbar/desconocido) | `OnsetRegion` (spinal/bulbar) | **Parcial-alta**; armonizar spinal con no bulbar y conservar desconocidos. |
| Tiempo desde inicio | `meses_desde_inicio`, derivado de fechas de síntomas y visita | `DiseaseDuration` hasta la evaluación; `DiagnosticDelay` hasta diagnóstico | **Parcial**; los anclajes temporales no son idénticos. Evitar tratarlos como equivalentes sin revisar definiciones y unidades en el XLSX. |
| ALSFRS-R total | `ALSFRS_R_Total` (0–48) | `ALSFRS-R_TotalScore` (0–48) | **Alta en escala**, con posible diferencia de fecha, fuente y procedimiento de administración. |
| Dominio bulbar | `bulbar` = habla + salivación + deglución (0–12) | Subescalas de habla, salivación y deglución (0–4 cada una) | **Alta**: se puede derivar la suma 0–12 si las tres subescalas están disponibles y se confirma su codificación. |
| Función respiratoria | `vc` (% previsto), FVC o SVC según disponibilidad; además `vc_tipo` y pendientes | `FVC%` (% previsto; media de tres maniobras) | **Parcial**: coincide la FVC porcentual; VOC-ALS describe medición sentada. No asumir equivalencia de protocolo, referencia normal, equipo o momento sin revisar metadatos. |
| Pendiente ALSFRS-R / progresión | `dfs` y pendientes calculados a partir de visitas longitudinales | `ProgressionRate` (pérdida de puntos ALSFRS-R/mes) | **Parcial**; concepto parecido, pero el cálculo de PRO-ACT requiere series y reglas propias. Solo comparar tras reproducir la fórmula exactamente. |
| FVC, ALSFRS-R respiratorio y estadificación | R3 y variables respiratorias por visita; eventos construidos desde seguimiento | Disnea, ortopnea, insuficiencia respiratoria y King’s stage | **Parcial** para descripción transversal de gravedad. King’s 4A/4B es estado clínico, no fecha observada de inicio de tratamiento. |
| Gastrostomía | Evento temporal aproximado por criterio PRO-ACT de Q3/Q5b y fecha de primera detección | Ítem de comida con gastrostomía y etapa 4A, pero no se describe fecha de inserción ni seguimiento del evento | **Insuficiente para validar** riesgo/incidencia a 6 o 12 meses. Podría describir estado o gravedad, no reproducir el endpoint temporal. |
| VNI | Evento temporal PRO-ACT según criterio de R3 y registros disponibles | Etapa 4B y medidas respiratorias; no se describe fecha de inicio VNI | **Insuficiente para validar** riesgo/incidencia temporal. Etapa 4B no se debe tomar como fecha de VNI. |
| Muerte / censura | Fecha de muerte y última visita para modelar eventos competitivos | El artículo no describe fechas de muerte ni duración de seguimiento vital en el fichero | **No compatible** para evaluar riesgo de muerte o censura temporal con la información publicada. Confirmar el diccionario y los ficheros autorizados antes de cerrar esta conclusión. |
| Acústica de voz | No medida en PRO-ACT | F0 medio/desviación, HNR, jitter y shimmer derivados de vocales y sílabas | **No hay emparejamiento directo**. No puede probarse la mejora predictiva añadiendo acústica a este modelo sin las mismas variables disponibles en datos de entrenamiento o una nueva cohorte emparejada. |
| Escala de disartria auto-reportada | No disponible como tal | Cuestionario Cantagallo de 35 ítems | **Complementaria**, útil para explorar experiencia comunicativa; no equivale a un endpoint de gastrostomía/VNI/muerte. |
| Repetición longitudinal | Visitas repetidas, landmarks y desenlaces temporales | Una sesión clínica y de voz descrita por participante | **Incompatible con validación dinámica**; VOC-ALS no aporta las trayectorias necesarias para probar predicciones actualizadas en cada visita. |

Las variables y definiciones de VOC-ALS de esta tabla se basan en el artículo: describe edad, sexo, onset region, duración, FVC%, ALSFRS-R total y subescalas, progresión, King’s stage, variables acústicas y cuestionario; las grabaciones publicadas corresponden a fonación de vocales y repetición de sílabas. La tabla PRO-ACT refleja las variables y derivaciones implementadas en `src/01_preparar_datos.py`, `src/02_tabla_landmarks.py` y `src/03_modelo_multinomial.py`.

## Ruta recomendada

1. **Conseguir acceso y revisar el diccionario real de Synapse.** Confirmar archivos, unidades, fechas, datos faltantes, identificador y condiciones de uso; el artículo indica que el acceso requiere cuenta Synapse registrada. No inferir columnas clínicas no enumeradas en la descripción publicada.
2. **Hacer una auditoría de variables sin entrenar modelos.** Contar participantes ALS con cada variable, comprobar FVC y subescalas disponibles, distribuciones, ausencias y definiciones temporales. Excluir controles sanos del análisis pronóstico.
3. **Si se mantiene el objetivo clínico actual, buscar otra cohorte externa** que tenga fechas longitudinales de VNI, gastrostomía, muerte y seguimiento/censura, además de covariables basales comparables. VOC-ALS por sí sola no cubre esos requisitos.
4. **Usar VOC-ALS como estudio transversal complementario**, si resulta pertinente: por ejemplo, asociación de características de voz con subescala de habla o bulbar, con validación cruzada agrupada por persona para evitar que sus ocho grabaciones aparezcan en particiones distintas. Presentarlo como análisis exploratorio de biomarcadores de habla, separado del rendimiento pronóstico.
5. **No añadir características acústicas al predictor PRO-ACT** hasta contar con entrenamiento y validación que midan voz con un protocolo compatible. Evaluar su valor incremental en una cohorte con predictores y desenlaces observados a lo largo del tiempo.

## Decisión provisional

VOC-ALS puede complementar la línea del proyecto sobre afectación bulbar y voz, pero **no debe denominarse validación externa del modelo de eventos actual**. La validación externa del pronóstico requiere otra cohorte longitudinal. Cualquier uso de las grabaciones debe respetar el consentimiento, las condiciones de Synapse y la protección reforzada de datos de voz.

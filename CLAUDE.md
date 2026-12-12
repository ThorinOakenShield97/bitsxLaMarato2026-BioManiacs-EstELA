<<<<<<< HEAD
@AGENT_CONTEXT.md
 
Antes de escribir código, sigue AGENT_CONTEXT.md. No cambies ninguna decisión sin preguntar.
Nunca leas ni escribas Marenostrum_password, ni copies datos dentro del repo.
 
=======
# bitsxLaMarató 2026 – Reto 1 ELA (IDIBELL)

Objetivo: predicción dinámica (actualizada en cada visita) de gastrostomía, VNI y muerte
como riesgos competitivos en ELA, y P(VNI antes que gastrostomía). Lo que más importa es
entender y explicar el modelo, no maximizar la métrica.

## Datos (FUERA del repo, nunca copiarlos dentro ni subirlos)
- PRO-ACT: ../Datasets/2026_07_28_PROACT_ALL_FORMS/F_PROACT_*.csv
- VOC-ALS: ../Datasets/ (zip)
- Salidas intermedias: data/processed/ (ignorado por git)
- El tiempo en PRO-ACT son días desde la entrada al ensayo (*_Delta). No hay fechas de calendario.

## Definiciones (slides del reto)
- Gastrostomía: Q3_Swallowing <= 1, o Q5b_Cutting_with_Gastrostomy informado.
- VNI: R_3_Respiratory_Insufficiency <= 3. Solo existe en ALSFRS-R; los pacientes con
  ALSFRS original (Q10_Respiratory sin R_1..R_3) no sirven para VNI.
- Muerte: DEATHDATA (Subject_Died == "Yes", Death_Days).

## Reglas metodológicas (obligatorias)
- Partición train/test SIEMPRE por subject_id, nunca por visita.
- En cada landmark solo se usan datos de visitas <= ese momento (nada del futuro).
- Los ítems que definen un evento (Q3, Q5a/Q5b, R_3) no entran como predictores de ese evento
  en su forma "evento"; la subescala bulbar en el landmark sí (es previa al evento).
- Censura y riesgos competitivos: no tratar la muerte como censura; no eliminar censurados.
- Reportar discriminación (AUC dependiente del tiempo) y calibración.

## Stack
Python 3, pandas, numpy, statsmodels, scikit-learn, lifelines, matplotlib/plotly, streamlit.
Código en src/, notebooks en notebooks/, app en app/.
## Decisiones
Antes de escribir código, lee docs/decisiones_modelo.md. No cambies ninguna decisión sin preguntar.

**PRO-ACT sí permite armar una cohorte longitudinal de prueba** con medidas clínicas y peso. Para empezar, priorizaría estos archivos:


| **ALSFRS** | 85.096 registros de 9.751 personas; incluye deglución (`Q3`), 5a/5b con y sin gastrostomía y los ítems respiratorios. Ojo: `ALSFRS_Total` y `ALSFRS_R_Total` son columnas distintas; el total revisado está menos completo. :codex-file-citation{path="/home/thorin/Escritorio/PRO-ACT/2026_07_28_PROACT_ALL_FORMS/F_PROACT_ALSFRS.csv" artifact_kind="workbook" purpose="source"} |

| **FVC** | 50.259 registros de 9.428 personas, con una columna temporal. Puede aportar trayectoria respiratoria; la medida de porcentaje previsto está menos completa que los valores en litros. :codex-file-citation{path="/home/thorin/Escritorio/PRO-ACT/2026_07_28_PROACT_ALL_FORMS/F_PROACT_FVC.csv" artifact_kind="workbook" purpose="source"} |

| **Vital signs** | 63.825 mediciones de peso de 10.144 personas; 8.194 tienen pesos en al menos dos momentos. Faltan unidades en 16.335 mediciones con peso, así que hay que normalizarlas antes de calcular cambios. :codex-file-citation{path="/home/thorin/Escritorio/PRO-ACT/2026_07_28_PROACT_ALL_FORMS/F_PROACT_VITALSIGNS.csv" artifact_kind="workbook" purpose="source"} |

| **ALS History y Demographics** | Aportan tiempos de inicio y diagnóstico, edad y sexo; `Disease_Duration` está vacío en el archivo de historia, así que habría que validar cualquier duración derivada de los otros tiempos. :codex-file-citation{path="/home/thorin/Escritorio/PRO-ACT/2026_07_28_PROACT_ALL_FORMS/F_PROACT_ALSHISTORY.csv" artifact_kind="workbook" purpose="source"} :codex-file-citation{path="/home/thorin/Escritorio/PRO-ACT/2026_07_28_PROACT_ALL_FORMS/F_PROACT_DEMOGRAPHICS.csv" artifact_kind="workbook" purpose="source"} |

| **Death data** | Incluye estado de mortalidad y `Death_Days` para 3.868 registros; puede ayudar a modelar la muerte como evento competidor, aunque el tiempo no está disponible para todos. :codex-file-citation{path="/home/thorin/Escritorio/PRO-ACT/2026_07_28_PROACT_ALL_FORMS/F_PROACT_DEATHDATA.csv" artifact_kind="workbook" purpose="source"} |

**Hallazgo importante:** `Adverse Events` contiene 246 registros de “Gastrostomy tube insertion” en 236 personas, con 243 tiempos de inicio informados. Es una posible etiqueta de gastrostomía para un subconjunto. Pero PRO-ACT describe estos datos como eventos registrados en historias clínicas, no como un registro completo y uniforme de procedimientos; la falta de una fila no demuestra que la persona no recibiera una gastrostomía. Vi eventos de fallo respiratorio y traqueostomía, pero no una etiqueta clara y sistemática de VNI/BiPAP. :codex-file-citation{path="/home/thorin/Escritorio/PRO-ACT/2026_07_28_PROACT_ALL_FORMS/F_PROACT_ADVERSEEVENTS.csv" artifact_kind="workbook" purpose="source"} La guía oficial explica que los deltas son días respecto al inicio del ensayo y que los eventos adversos pueden no estar relacionados con el tratamiento. [Guía de PRO-ACT](https://ncri1.partners.org/ProACT/Document/DisplayLatest/2)

Para el primer modelo, alinearía ALSFRS, FVC y peso por `subject_id` y delta temporal, usando solo mediciones anteriores a cada predicción. La fecha de inserción en eventos adversos serviría como señal parcial para contrastar el proxy de ALSFRS, no como desenlace completo. Esto matiza la presentación: hay algunas fechas codificadas de gastrostomía, aunque no un desenlace estandarizado para toda la cohorte. :codex-file-citation{path="/home/thorin/Descargas/De la neurona al model de predicció_ ELA, dades i biaixos — R1 · bitsxLaMarató 2026.pdf" purpose="source"}
>>>>>>> c552d8ca7e1b1db2b5d171e6330e3ae2f818cf0c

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
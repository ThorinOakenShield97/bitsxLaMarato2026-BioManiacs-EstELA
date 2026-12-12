Lee AGENT_CONTEXT.md. Trabaja solo dentro de modelo_DAVID_CLAUDE_OPUS/.
Crea src/05_robustez.py. Usa los mismos folds y el mismo código de evaluación que 03.
Antes de programar, dame el plan en 5-10 líneas y espera mi OK.

A. Sensibilidad solo gastrostomía (muestra de sensibilidad, 8.892 pacientes):
   modelo landmark con 3 salidas (0 sin evento, 1 gastrostomía, 2 muerte), mismos predictores
   salvo los respiratorios del ALSFRS-R (no existen en la escala antigua) + vni_basal con su
   indicador. Compara con el modelo principal (para el principal, gastrostomía = solo gastrostomía
   + ambos): odds ratios de bulbar, peso, ΔFS y edad; AUC y predicho/observado a 6 y 12 meses.

B. Comparación con Lizio 2026 (solo como referencia, sin reentrenarlo):
   AF-PM: logit(p) = 3.324 + 0.073·edad − 0.694·bulbar − 0.032·FVC%.
   Aplícalo en la primera visita de la muestra principal (con FVC%; si solo hay SVC, indícalo
   y analiza aparte). Desenlace: gastrostomía (solo gastrostomía o ambos) en 6 meses.
   Compara AUC y calibración con nuestro modelo en el mismo horizonte, con IC 95 % por bootstrap.
   Explica las diferencias: Lizio predice probabilidad binaria a 6 meses en una cohorte clínica
   italiana con 52 % de eventos; PRO-ACT tiene muchos menos.

C. Calibración y AUC por subgrupos (validación "interna-externa"), a 12 meses, landmark = primera
   visita, para solo gastrostomía, solo VNI y "respiración antes o a la vez":
   inicio bulbar / no bulbar; ΔFS por terciles (lento/intermedio/rápido); sexo; edad < 60 / >= 60;
   vc_tipo FVC / SVC. Tabla con n, eventos, AUC [IC] y predicho/observado. Señala los subgrupos
   donde el error de calibración supere 5 puntos.

Salidas en results/robustez.md con una conclusión en lenguaje sencillo al final, y gráficos en
results/. Añade las decisiones nuevas al final de AGENT_CONTEXT.md.
Lee AGENT_CONTEXT.md, modelo_FINAL/results/modelo_final.md y modelo_FINAL/web/docs/MODEL_SPEC.md.
Vamos a portar el modelo final a una web en React + TypeScript (la hará Codex). Tu tarea es la
FASE 0: exportar desde Python todo lo necesario para que la web reproduzca el modelo EXACTAMENTE.
Trabaja solo en modelo_FINAL/ (scripts en src/, salidas en web/model/ y web/docs/). No toques
app/ de Streamlit (es el plan B) ni las carpetas de los compañeros.
Dame el plan en 5-10 líneas y espera mi OK. Objetivo: terminar hacia las 16:30.

1. Auditoría de MODEL_SPEC.md: compara cada regla con src/*.py y app/motor.py. Corrige el
   documento donde discrepe y resuelve TODOS los [VERIFICAR F0]: lista exacta y orden de
   variables, unidad/escala con la que entra cada una al predictor lineal, codificación y
   categorías de referencia, forma exacta del horizonte (s, s², centrado), indicadores y alias,
   signo del cambio de peso, definición exacta de las ventanas, tratamiento de duplicados y
   rangos de plausibilidad. Al final, una tabla "Cambios respecto al borrador".

2. src/export_web.py → web/model/:
   a) modelo_web.json: versión, fecha, sha256, metodo_ajuste, variables (en orden, con tipo,
      escala, referencia, mediana, p1/p99), coeficientes por categoría (incluidos intercepto y
      horizonte), indicadores y alias, reglas (ventanas, filtros, mínimos), avisos (códigos,
      textos es/ca, umbrales) y cifras descriptivas del evento siguiente.
   b) golden/: al menos 60 pacientes SINTÉTICOS (nunca copiados de PRO-ACT) con 1-6 visitas
      cada uno, que cubran: valores típicos, ausentes de cada variable, fuera de rango, ventanas
      justo en el límite (29/30/31 días; 59/60/61; 89/90/91), saltos de peso > 30 %, FVC frente a
      SVC, inicio desconocido, sin fecha de inicio, visitas el mismo día y casos "no aplica".
      Para cada visita landmark guarda TODOS los intermedios calculados con motor.py: variables
      derivadas, vector de diseño con nombres, η por categoría y mes, p por categoría y mes,
      S(s), CIF por categoría H = 1..12, P(respiración antes o a la vez), avisos y
      contribuciones frente a la referencia. Comprueba que motor.py y src/03 coinciden en todos.
   c) resultados/: JSON AGREGADOS para el panel científico (nunca un valor por paciente; suprime
      grupos con n < 20): diagrama de flujo, calibración por deciles (6 y 12 m), AUC con IC,
      subgrupos, comparación con Lizio (con Brier), ablación, sensibilidad de la ventana de
      muerte, curvas de decisión (beneficio neto por umbral 5-50 % y tablas "por cada 100"),
      voz (resumen), evento siguiente y, si ya existe results/validacion_interna_externa.md, sus
      cifras (si no, un campo "pendiente": true).
   d) demo/pacientes_demo.json: 5-8 pacientes inventados con historia clínica verosímil y un
      guion de demostración (qué mostrar en cada paciente).
   e) textos/: redacción simplificada del ALSFRS-R (es y ca) con su aviso, y los textos de
      avisos y limitaciones.
   f) web/model/README.md: qué es cada archivo, cómo se regenera y la regla "la web no edita
      nada de esta carpeta".
3. Comprobaciones automáticas en export_web.py: que no se exporta ningún identificador ni fila
   de paciente real, que la suma S(H) + Σ CIF = 1, y que el sha256 coincide con el contenido.
4. Actualiza web/docs/MODEL_SPEC.md con la versión definitiva y añade al final de
   AGENT_CONTEXT.md la sección "## Portal web (fase 0)".
No hagas commit; dime qué archivos se han generado y cualquier decisión que necesite mi OK.

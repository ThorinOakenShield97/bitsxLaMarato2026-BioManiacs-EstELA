Lee AGENT_CONTEXT.md. Trabaja solo en modelo_DAVID_CLAUDE_OPUS/. Crea src/06_utilidad_clinica.py
usando las predicciones fuera de fold de 03 (landmark = primera visita). Dame el plan en 5 líneas
y espera mi OK.

1. Curva de decisión (net benefit, Vickers) para dos decisiones:
   a) "Plantear la gastrostomía ya" según P(respiración antes o a la vez) a 6 y 12 meses.
   b) "Derivar a valoración respiratoria/VNI" según P(solo VNI + ambos) a 6 meses.
   Umbrales de 5 % a 50 %. Compara con "actuar en todos" y "en ninguno", y con una regla simple
   clínica (por ejemplo, FVC < 50 % o bulbar <= 6) para que se vea qué aporta el modelo.
   El beneficio neto debe tener en cuenta la censura y los riesgos competitivos (usa la incidencia
   observada con Aalen-Johansen en cada grupo, no una etiqueta binaria que ignore censurados).
2. Para 2-3 umbrales concretos (por ejemplo, 20 %, 30 %), una tabla "por cada 100 pacientes":
   a cuántos se les plantearía, cuántos de ellos tendrán el evento y cuántos casos se escapan.
3. Gráficos en results/ y results/utilidad.md con una conclusión en lenguaje sencillo.
4. Añade el aviso de la app: si falta ΔFS (sin fecha de inicio), la predicción respiratoria es
   menos fiable (AUC 0,56 en ese subgrupo). Anótalo en AGENT_CONTEXT.md como requisito de la app.
Lee AGENT_CONTEXT.md. Trabaja solo en modelo_DAVID_CLAUDE_OPUS/. Crea una app Streamlit en
app/app.py que use SOLO results/modelo_coeficientes.json y resultados agregados de results/
(nunca datos de pacientes ni data/processed/: la app puede ser pública). Instala en .venv lo que
falte (streamlit, plotly). Dame el plan en 5-10 líneas y espera mi OK.

1. Entrada: formulario con los valores de una visita (edad, sexo, sitio de inicio, meses desde el
   inicio de síntomas, subescalas bulbar y respiratoria o los 12 ítems, capacidad vital % y si es
   FVC o SVC, peso actual y de la primera visita) y 3 pacientes de ejemplo INVENTADOS y
   verosímiles (inicio bulbar rápido; inicio espinal con caída de capacidad vital y bulbar
   conservada; progresión lenta). Se pueden añadir varias visitas a un paciente; la app calcula
   pendientes y ΔFS.
2. Cálculo: reproduce exactamente el modelo landmark (imputación, indicadores, horizonte s,
   incidencias acumuladas). Test en tests/test_app.py que compare la app con
   src/03_modelo_landmark.py para varios vectores de entrada.
3. Vista neurólogo: curvas de incidencia acumulada a 12 meses (solo gastrostomía, solo VNI,
   ambos, muerte), valores a 3/6/12 meses, P(respiración antes o a la vez) con indicador de color
   según umbrales ajustables (por defecto 20 % y 30 %, citando que el modelo aporta más beneficio
   neto entre el 12 % y el 50 % a 12 meses), y qué variables empujan el riesgo (contribución de
   cada variable frente a un paciente de referencia).
4. Vista paciente/familia: lenguaje sencillo, en frecuencias ("de cada 100 personas en una
   situación parecida, unas 25..."), con pictograma de 100 personas. Si el riesgo respiratorio
   es alto: "conviene hablar pronto con el equipo sobre la gastrostomía". Nunca órdenes clínicas.
5. Evolución: gráfico de las visitas (bulbar, respiratoria, capacidad vital) con la predicción en
   cada una, para ver cómo se actualiza.
6. Avisos leídos del campo "avisos" del JSON (por ejemplo, sin ΔFS → predicción respiratoria menos
   fiable).
7. Pacientes nuevos: valida las entradas con los rangos del entrenamiento (guarda en el JSON los
   percentiles 1 y 99 de cada variable desde 03) y avisa si algún valor está fuera, o si el
   paciente ya tiene gastrostomía o VNI (el modelo no aplica).
8. Privacidad: lo introducido vive solo en la sesión; no se guarda ni se envía. Si da tiempo,
   botón para descargar un informe (PNG o PDF).
9. Pestaña "Sobre el modelo": datos y diagrama de flujo (agregados), calibración, comparación con
   Lizio, curva de decisión, resultado de la voz (sin usarla en el cálculo) y limitaciones, con
   las citas (PRO-ACT, Lizio 2026, Roche 2012, Dubbioso 2024).
10. Pie fijo: entrenado con pacientes de ensayos clínicos (PRO-ACT), solo validación interna,
   apoyo a la decisión compartida, no sustituye el criterio clínico.
Gráficos con Plotly, tema sobrio de aspecto clínico en .streamlit/config.toml. Idioma: castellano
(si da tiempo, selector catalán/castellano). Explica cómo arrancarla (streamlit run ...).
11. Diseño "calma clínica" y accesible para ELA: paleta azul profundo (#1E3A8A), verde salvia
    (#10B981) y fondo claro (#F8FAFC); botones y textos grandes, alto contraste, poco texto por
    pantalla, que funcione bien en el navegador del móvil.
12. Modo de entrada conversacional del ALSFRS-R: una pregunta por pantalla con opciones grandes
    (además del formulario rápido para el neurólogo). Las subescalas se calculan de los ítems.
13. Panel del neurólogo con 4-6 pacientes INVENTADOS y un semáforo (verde/amarillo/rojo) según
    P(respiración antes o a la vez) y los umbrales elegidos; al pulsar un paciente se abre su ficha.
14. Dos perfiles mediante pestañas (Neurólogo / Paciente y familia), sin login ni base de datos.
NO incluir: análisis de voz en el cálculo, chat, videollamada, cambios de medicación ni
almacenamiento de datos.
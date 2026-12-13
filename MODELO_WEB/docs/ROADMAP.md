# Hoja de ruta de MODELO_WEB

## Hecho en esta integración

- Copia aislada del portal React para preservar `MODELO_NUEVO/web` como referencia intacta.
- Artefacto XGBoost M3, configuración, manifiesto, SHA-256 y ejemplo de referencia incluidos localmente.
- Motor de inferencia del booster y cálculo de riesgos acumulados a 12 meses.
- Formulario y derivaciones ajustados a las siete variables del modelo; campos clínicos auxiliares para elegibilidad.
- Pantallas de paciente/familia, profesional, calidad, evolución, demos, ayuda e informe adaptadas.
- Panel científico actualizado con las métricas exploratorias de XGBoost y sus limitaciones.

## Siguientes pasos

1. Comparar numéricamente el ejemplo de referencia con `XGBoost_7v_model/predict.py`, incluidos 3, 6 y 12 meses y curvas mensuales.
2. Hacer revisión visual de los tres pasos en escritorio y móvil; ajustar sólo estilos y textos de MODELO_WEB.
3. Revisar en equipo la equivalencia clínica de las reglas de Q3/Q5b/Q12 y de FVC/SVC/peso.
4. Añadir validación automatizada del motor basada en el ejemplo exportado y casos ficticios, sin datos personales.
5. Antes de plantear uso clínico, evaluar en el holdout interno no consultado para selección y planificar validación externa independiente.

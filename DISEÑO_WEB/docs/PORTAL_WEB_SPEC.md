# Especificación del portal DISEÑO_WEB

## Interfaz

Se conserva la identidad visual desarrollada en `modelo_THORIN_CODEX` y el flujo de tres pasos de `MODELO_NUEVO/web`: preparar visita, verlo juntos y detalle profesional. También se mantienen ayuda y preguntas frecuentes, ejemplos ficticios, una visita como mínimo, mediciones opcionales, revisión de datos, curvas, panel científico e informe imprimible.

## Integración XGBoost

El motor TypeScript ejecuta localmente el booster incluido en `model/xgboost/model.json`; no realiza llamadas de red. La ficha y las pantallas usan el contrato descrito en `MODEL_SPEC.md`. Los elementos propios del modelo logístico (contribuciones al logit, análisis de decisión, perfiles de centro del modelo logístico) se eliminan de esta integración porque no son explicaciones respaldadas por el XGBoost.

## Flujo de datos

El profesional introduce edad basal, duración de síntomas y subescalas bulbar, respiratoria y motora por visita. Puede añadir Q3, Q5b, Q12, indicadores de tratamiento, capacidad vital y peso para elegibilidad y derivaciones. Capacidad vital y peso son opcionales; las ausencias se comunican y el modelo aplica la imputación exportada. El navegador conserva los datos solo en memoria de la sesión.

## Alcance clínico

La estimación acompaña una conversación compartida. Predice eventos y tratamientos registrados en PRO-ACT, no su necesidad clínica ni cuándo iniciarlos. La evaluación es interna, exploratoria y no externa; sus métricas no son una certeza individual.

El ajuste local experimental de XGBoost utiliza su propio formato y se describe en [el contrato del modelo](MODEL_SPEC.md).

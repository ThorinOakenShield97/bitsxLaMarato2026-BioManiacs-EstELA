# Instrucciones de MODELO_WEB

Este directorio es la integración final del portal: conserva la interfaz y el flujo de `MODELO_NUEVO/web` e incorpora el modelo **XGBoost M3 de siete variables**.

## Fuentes de lectura

- `MODELO_NUEVO/web/`: referencia del diseño y del comportamiento actual del portal.
- `XGBoost_7v_model/CLAUDE.md`, `README.md`, `predict.py`, `artifacts/config.json` y `artifacts/model.ubj`: contrato y evaluación del modelo nuevo.
- Ambas carpetas son referencias de solo lectura para este trabajo. Los cambios de integración se hacen aquí.

## Reglas del proyecto

- Mantener la identidad visual y el flujo de tres pasos del portal de Codex.
- `model/xgboost/` contiene el artefacto exportado, su configuración, huella y manifiesto. El motor debe respetar el orden de las siete entradas, imputación, escalado, términos temporales, etiquetas y reglas de elegibilidad del XGBoost.
- No mostrar contribuciones lineales, curvas de decisión, calibración por centro ni resultados del modelo logístico como si fueran aplicables al XGBoost.
- La evaluación disponible es interna y exploratoria; indicar que no existe validación externa y que el conjunto de selección participó en la elección del modelo.
- Sin servidores, cuentas, telemetría ni solicitudes de red en tiempo de ejecución. Los datos clínicos permanecen en la pestaña.
- Usar únicamente datos sintéticos en demostraciones. Lenguaje prudente: el modelo estima eventos registrados en PRO-ACT; no establece necesidad clínica ni recomienda tratamientos.
- Mantener castellano y catalán sincronizados.
- No hacer commit ni push salvo que el usuario lo solicite.

## Verificación

- `npm run typecheck`
- `npm run build`
- Para la equivalencia numérica con XGBoost, usar `model/xgboost/expected_example.json` como referencia y comparar con `XGBoost_7v_model/example.json` y `predict.py`.

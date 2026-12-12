# Portal web Codex

Interfaz web estática en castellano y catalán para revisar en una visita compartida las estimaciones del modelo predictivo del equipo. No usa Streamlit ni dependencias de ejecución.

## Ejecutar en local

Desde `modelo_THORIN_CODEX/`:

```bash
python3 -m http.server 8000
```

Abre <http://localhost:8000/app/web/>. El navegador carga el artefacto local `results/modelo_web.json` y valida sus bytes con `results/modelo_web.json.sha256` antes de calcular. Para usar Web Crypto se recomienda `localhost` o HTTPS; abrir `index.html` directamente como `file://` no está soportado.

## Fuente del modelo

El JSON es una copia byte a byte de `modelo_FINAL/web/model/modelo_web.json`, con su archivo SHA-256, guardada dentro de `modelo_THORIN_CODEX/results/`. El original de `modelo_FINAL/` y las carpetas de los compañeros se consultan en modo lectura y no se modifican. Si el equipo actualiza el modelo, hay que copiar el nuevo JSON y su checksum, y actualizar esta nota.

El cálculo JavaScript sigue la estructura y reglas descritas por `modelo_FINAL/web/docs/MODEL_SPEC.md` y el motor de referencia `modelo_FINAL/web/src/engine/`. Incluye agregación por fecha, preferencia FVC/SVC, selección temporal de mediciones, conversión y filtros de peso, pendientes, imputación, criterios de aplicabilidad, avisos y CIF a 3, 6 y 12 meses. Las probabilidades solo se muestran si la última visita sigue siendo aplicable.

## Estado actual y límites

- El prototipo visual y el flujo de tres pantallas ya funcionan. Se corrigió el error de acceso a `date` al abrir el detalle clínico.
- El formulario actual permite introducir totales/subescalas resumidos de ALSFRS-R, Q3, registro de gastrostomía, R3, VNI, capacidad vital, peso y fechas. No incluye todavía la captura opcional de los 12 ítems individuales; el equipo puede añadirla más adelante sin cambiar el contrato del modelo.
- Los avisos que vienen del JSON se presentan cuando faltan variables, los valores quedan fuera de percentiles de entrenamiento, las mediciones son antiguas o una pendiente no se puede calcular.
- **La paridad numérica del motor de navegador con los casos sintéticos de referencia de `modelo_FINAL/web/` todavía está pendiente.** Hasta comparar caso por caso, esta versión es de desarrollo; no debe usarse para decisiones clínicas ni presentarse como una demostración validada.
- El navegador no guarda las entradas en cuentas, almacenamiento local ni cookies, ni las envía a un servicio. Las peticiones se limitan a recursos estáticos locales.
- La mortalidad forma parte del cálculo aunque la vista compartida oculte su desglose hasta que se active la opción.

Q3, Q5b, R3 y las casillas de tratamiento implementan criterios operativos del desenlace en PRO-ACT. No son recomendaciones sobre cuándo iniciar un tratamiento. El modelo predice tratamientos registrados en esa cohorte, no necesidad clínica.

## Siguiente fase

Comparar el motor web contra los 72 pacientes sintéticos de referencia y sus 145 evaluaciones aplicables del proyecto final, con tolerancia numérica documentada. Revisar también casos no aplicables, fechas repetidas, unidades de peso, datos antiguos y límites de ventana. Corregir discrepancias antes de ampliar la interfaz.

La hoja de ruta está en [`../../docs/ruta_implementacion_portal_web.md`](../../docs/ruta_implementacion_portal_web.md).

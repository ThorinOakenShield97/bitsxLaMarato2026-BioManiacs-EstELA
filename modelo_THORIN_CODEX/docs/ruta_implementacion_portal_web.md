# Ruta de implementación del portal web Codex

**Estado (12/12/2026):** prototipo visual funcional; motor local conectado a una copia del artefacto web final y portado a JavaScript. La paridad numérica del port sigue pendiente. La siguiente tarea es verificarla contra las referencias sintéticas antes de presentar la app como demo.

**Alcance:** solo `modelo_THORIN_CODEX/`. Las carpetas de David y Zhip y `modelo_FINAL/` se consultan en modo lectura y no se modifican. Está autorizada la copia del artefacto web del modelo final a `modelo_THORIN_CODEX/results/` para alimentar nuestro portal.

## Objetivo

Construir un portal web adaptable a móvil que ayude al neurólogo, a la persona con ELA y a su familia a revisar juntos la evolución nutricional y respiratoria. Debe explicar de forma sencilla las estimaciones del modelo Codex, mostrar el detalle clínico cuando se necesite y facilitar una conversación informada.

El portal predice tratamientos registrados en PRO-ACT —gastrostomía y VNI— y otros eventos competitivos según el modelo. No estima directamente cuándo un tratamiento es necesario, no recomienda iniciarlo y no sustituye la valoración clínica ni las preferencias de la persona.

## Principios que guían el trabajo

- **Una visita compartida, dos niveles de lectura:** una vista principal clara para conversar y un detalle técnico opcional para el profesional.
- **Primero responder a la pregunta:** explicar la probabilidad de que la respiración preceda o coincida con la nutrición, junto con el contexto de los otros eventos y de permanecer sin evento observado.
- **Actualizar en cada visita:** cada nueva visita genera una estimación desde esa fecha. La trayectoria no debe confundirse con un pronóstico único que se prolonga sin actualizar.
- **Entradas sencillas y trazables:** ayudar a introducir mediciones y visitas previas; mostrar qué variables derivadas se han calculado, con qué fechas y unidades.
- **Comunicación prudente:** porcentajes legibles y redondeados, sin semáforos ni umbrales de acción no validados. Explicar incertidumbre y limitaciones.
- **Accesibilidad para ELA:** móvil, teclado, pulsadores y seguimiento ocular; evitar interacciones que dependan del ratón, desplazamientos innecesarios y texto pequeño. Preparar castellano y catalán.
- **Privacidad por defecto:** cálculo local en el navegador; sin cuenta, backend clínico, telemetría ni persistencia de datos de pacientes en el MVP. Usar solo casos ficticios en las demostraciones.
- **No regresión del predictor:** el portal usa como referencia `modelo_FINAL/web/model/modelo_web.json` y debe reproducir `modelo_FINAL/web/src/engine/` para las mismas entradas antes de sustituir la app de referencia.

## Qué podemos aprender de las otras apps

La revisión fue de solo lectura en las carpetas de los modelos de compañeros. El usuario ha autorizado explícitamente consultar y copiar artefactos de modelo para el portal, sin modificar los originales.

### Patrones que sí podemos adaptar

- De la app de David: presentar varias visitas como una trayectoria; separar una vista para el profesional y otra para paciente/familia; usar ejemplos ficticios para enseñar cómo se actualiza una estimación.
- De la app de Zhip: reservar curvas acumuladas, escenarios hipotéticos y explicación de variables para un panel clínico ampliado; mantener métricas y evaluación en una sección técnica.

### Límites al reutilizar esas ideas

- El portal utiliza una copia íntegra del artefacto web del modelo final (`modelo_FINAL/web/model/modelo_web.json`) y su SHA-256, guardados como `modelo_THORIN_CODEX/results/modelo_web.json` y `modelo_web.json.sha256`. El original permanece intacto; si cambia, se debe copiar de nuevo y verificar paridad.
- No se copiarán datos por paciente, predicciones individuales, capturas ni artefactos no autorizados de las carpetas de los compañeros. Sus modelos exploratorios no se mezclarán como si fueran el predictor final.
- Las salidas y métricas de modelos distintos no se mostrarán como si fueran resultados Codex.
- Los escenarios hipotéticos y las contribuciones de variables pueden confundirse con efectos causales; no entran en la primera versión para pacientes.
- La interfaz de Codex no usará semáforos ni niveles de riesgo bajo/medio/alto sin una política clínica validada.
- Los ejemplos serán sintéticos y calculados con el predictor Codex una vez comprobada la paridad del motor web.

## Decisión técnica inicial

Crear una aplicación estática independiente en `modelo_THORIN_CODEX/app/web/`, con HTML, CSS y JavaScript modular del navegador, sin framework ni dependencias de ejecución. No usar Streamlit para el portal. Esta opción permite desarrollar y ejecutar el prototipo sin instalar paquetes y no requiere servidor de pacientes. Si más adelante la complejidad lo justifica, se podrá valorar un framework manteniendo el mismo contrato del predictor.

El portal carga la copia local `modelo_THORIN_CODEX/results/modelo_web.json`, copiada sin cambios de `modelo_FINAL/web/model/modelo_web.json`. El código de predicción se separa de los componentes visuales y se compara con el motor de referencia `modelo_FINAL/web/src/engine/`.

Una web estática reduce la transmisión de información, pero no basta por sí sola para prometer privacidad local. Antes de hacer esa afirmación, se comprobará que la app no envía entradas, no usa analítica ni guarda valores en almacenamiento local o cookies. Los recursos estáticos y coeficientes sí se descargan para abrir la aplicación.

## Fases de trabajo

### Fase 0 — Congelar el contrato del modelo (completada)

**Objetivo:** saber exactamente qué puede calcular y mostrar la interfaz.

1. Registrar las entradas, categorías, transformaciones, imputaciones, horizontes y criterios de no aplicabilidad de `modelo_FINAL/web/model/modelo_web.json`, `modelo_FINAL/web/docs/MODEL_SPEC.md` y `modelo_FINAL/web/src/engine/`.
2. Separar las variables que se introducen directamente de las que pueden derivarse de visitas fechadas.
3. Documentar las reglas de cálculo, unidades, ventanas temporales y qué hacer cuando no hay medidas suficientes.
4. Aclarar que `Q3`, `Q5b` y `R3` son criterios operativos del desenlace en PRO-ACT; no se presentarán como indicaciones clínicas universales.
5. El equipo final ya proporciona entradas sintéticas y salidas de referencia para verificar el port del motor.

**Salida:** contrato y conjunto de referencia reproducible dentro de `modelo_FINAL/web/`. El artefacto y los ficheros de referencia se consultan en modo lectura.

### Fase 1 — Prototipo visual (completada; revisión continua)

**Objetivo:** validar jerarquía, lenguaje, accesibilidad y recorrido antes de conectar predicciones.

Pantallas iniciales:

1. **Inicio:** propósito, límites del modelo y botón para iniciar una visita o abrir una demo sintética.
2. **Preparar visita:** datos clínicos actuales y visitas previas; campos agrupados por función, respiración, nutrición y contexto; unidades y fechas visibles.
3. **Vista compartida:** respuesta principal, riesgos a 3/6/12 meses, escenario sin evento y resumen en lenguaje sencillo.
4. **Detalle profesional:** entradas utilizadas, variables derivadas, datos ausentes, criterios de aplicabilidad y notas metodológicas.
5. **Resumen para llevar:** hoja imprimible generada en el dispositivo, sin guardado automático.

La vista compartida permitirá adaptar la explicación de mortalidad según las preferencias conversadas con la persona. Si se oculta su cifra, seguirá incluida en el cálculo; se explicará que el resto de resultados visibles no constituye la distribución completa y no se reclasificará la mortalidad como “sin evento”.

**Salida:** prototipo navegable con cálculo local y etiqueta de desarrollo. Ya están implementadas las vistas compartida y profesional, el resumen imprimible, la preferencia sobre el desglose de mortalidad y una primera captura longitudinal. Ajustar la interfaz conforme avance la paridad y la revisión de accesibilidad.

### Fase 2 — Motor Codex en JavaScript y paridad (en curso)

**Objetivo:** portar el cálculo actual sin cambiar la definición estadística.

1. Leer el JSON canónico y reproducir orden de variables, imputación, indicadores de ausencia, categorías y forma del horizonte. El primer port ya está implementado en `app/web/engine.js`.
2. Reproducir la probabilidad mensual y las incidencias acumuladas para los cinco desenlaces competitivos. El código local ya implementa esta ruta.
3. Implementar los horizontes actuales de 3, 6 y 12 meses. El portal ya los presenta.
4. Ejecutar ahora la comparación caso por caso con los 72 pacientes sintéticos y 145 evaluaciones aplicables de `modelo_FINAL/web/`; comprobar también casos no aplicables y calidad de datos. Corregir discrepancias antes de integrar resultados.
5. No añadir recalibración, predictores, reglas clínicas ni cambios de horizonte en esta fase.

**Criterio de aceptación:** coincidencia numérica con el motor de referencia de `modelo_FINAL/web/` dentro de tolerancia documentada para todos los casos aplicables, y coincidencia de aplicabilidad, transformaciones y avisos en los casos restantes.

### Fase 3 — Captura clínica y cálculos derivados (parcial)

**Objetivo:** reducir cálculos manuales del profesional sin ocultar el origen de los datos.

- Introducir datos por visita, con fecha/mes, unidades y fuente. El formulario actual ya permite varias fechas, unidad kg/lb, resúmenes ALSFRS-R, FVC/SVC, peso, eventos y marca de autoinforme.
- Calcular ΔFS, cambio de peso y pendientes solo con las mismas definiciones del entrenamiento y datos suficientes.
- Mostrar junto a cada derivado las visitas usadas y el cálculo de forma desplegable.
- Si faltan visitas o no se cumplen las ventanas mínimas, marcar el valor como ausente y aplicar únicamente el comportamiento ya previsto por el modelo.
- Permitir corrección clínica solo de forma explícita, dejando visible el valor usado y su origen durante la sesión.
- Aplicar los criterios de aplicabilidad como criterios del modelo y no como diagnóstico ni recomendación.

### Fase 4 — Presentación compartida y accesibilidad

- Resaltar riesgos redondeados y el escenario sin evento; no mostrar decimales que sugieran precisión injustificada.
- Explicar la frecuencia natural como traducción de una probabilidad, sin insinuar que existe una cohorte idéntica a la persona.
- Mostrar incertidumbre solo cuando haya un método y una interpretación definidos para la estimación concreta; el AUC no se usará como intervalo individual.
- Añadir explicación accesible de PEG, VNI, eventos competitivos, horizonte y límites de PRO-ACT.
- Incorporar navegación por teclado/pulsador, compatibilidad con seguimiento ocular, contraste, ampliación de texto y reducción de animación.
- Crear una versión imprimible local del resumen y preguntas neutrales para la siguiente conversación.

### Fase 5 — Demostración sintética y revisión con usuarios

Preparar cuatro perfiles inventados: predominio respiratorio, predominio nutricional, evolución relativamente estable y datos incompletos. No elegir manualmente porcentajes. Cada ficha debe ser sintética, pasar por el motor Codex verificado y explicar qué ilustra sin recomendar una intervención.

Revisar el prototipo con profesionales, personas con ELA y familiares. Comprobar si pueden:

- explicar con sus palabras qué significan y qué no significan los porcentajes;
- identificar qué visita y qué datos originaron la estimación;
- distinguir el orden de eventos de la necesidad clínica de un tratamiento;
- encontrar los límites y los datos ausentes sin ayuda;
- usar el flujo con teclado, pulsador o seguimiento ocular y en pantalla móvil.

### Fase 6 — Preparar la demo y despliegue estático

Solo después de la revisión: elegir alojamiento estático, comprobar que no se transmiten entradas ni hay analítica, revisar dependencias y accesibilidad, añadir instrucciones de ejecución local y publicar una demo con datos sintéticos. No habilitar almacenamiento de historiales reales como parte de esta fase.

## Recorrido principal de la primera versión

```mermaid
flowchart LR
    A[Inicio y límites] --> B[Preparar visita]
    B --> C{¿Datos y criterios aplicables?}
    C -->|Sí| D[Calcular localmente]
    C -->|Falta información o no aplica| E[Explicar el motivo]
    D --> F[Vista compartida]
    F --> G[Detalle profesional opcional]
    F --> H[Preguntas y resumen imprimible]
    D --> I[Nueva visita]
    I --> B
```

## Alcance del primer MVP

Incluye:

- web estática en castellano y catalán, adaptable a móvil;
- entrada de una visita y visitas previas necesarias para variables derivadas;
- predictor Codex con paridad verificada;
- resultados competitivos a 3, 6 y 12 meses, con escenario sin evento;
- vista compartida, detalle profesional, avisos y resumen imprimible;
- cuatro ejemplos sintéticos;
- sin cuentas, base de datos, analítica ni persistencia de datos introducidos.

Queda fuera del MVP: recomendaciones automáticas, semáforos, decisión terapéutica, historiales persistentes, integración con historia clínica, comparador de modelos en la consulta, escenarios causales, voz/VOC-ALS y afirmaciones de validación externa.

## Condiciones para considerar lista la primera demo

- El motor web coincide con el motor Codex de referencia en los casos definidos.
- Los resultados se identifican como estimaciones de PRO-ACT y tratamientos registrados, no como necesidad clínica.
- La interfaz explica eventos competitivos, datos ausentes y limitaciones sin saturar la vista principal.
- La preferencia sobre mostrar mortalidad se respeta sin alterar su inclusión en el cálculo.
- La app funciona en móvil y se recorre sin ratón.
- Las entradas no se guardan ni se transmiten; los ejemplos son ficticios.
- La explicación no activa decisiones clínicas automáticamente.

## Siguiente entregable

Completar la **Fase 2**: comparar el motor JavaScript con el conjunto sintético de referencia del portal final, corregir diferencias y documentar tolerancias. Hasta cerrar esa comparación, mantener el aviso de prototipo y no presentar la aplicación como herramienta clínica ni demo validada.

# XGBoost_7v_model · bitsxLaMarató 2026 · Reto 1 de IDIBELL

Trabaja desde esta carpeta como raíz del proyecto. Responde en español. La prioridad es adaptar el prototipo existente para una demostración comprensible para neurología, pacientes y familias. Conserva su navegación y las funciones útiles. Mantén el proyecto portable, sin rutas absolutas locales ni dependencias de otros modelos del repositorio.

## Flujo de Diseño y Desarrollo Web
Siempre que vayas a crear, modificar o rediseñar interfaces web, sigue este orden estricto:
1. **Sistema Visual:** Si existe `@DESIGN.md` en la raíz, respeta sus colores, tipografías y espaciados al 100%.
2. **Dirección y UI:** Usa las skills `frontend-design`, `ui-ux-pro-max` y `taste-skill` para diseñar componentes modernos, con jerarquía clara y cero clichés genéricos de IA.
3. **Auditoría Técnica:** Antes de dar por terminado el código, revísalo aplicando las reglas de `vercel-labs` (accesibilidad, formularios y buenas prácticas).
4. **Verificación Real:** Usa `playwright-cli` para levantar/abrir la web en local, tomar capturas en escritorio y móvil, y corregir cualquier desajuste visual que veas en las imágenes.

En esta instalación, busca las skills en `~/.claude/skills/<nombre>/SKILL.md`. El nombre local de `taste-skill` es `design-taste-frontend`. Las directrices de Vercel están en `web-design-guidelines`. Para `@DESIGN.md`, comprueba el archivo `DESIGN.md` en esta raíz. Si falta, toma el prototipo como referencia visual. Si la terminal no encuentra `playwright-cli`, activa Node mediante NVM y verifica `playwright-cli --version`. Arranca Streamlit antes de abrir la URL local con Playwright.

## Qué queremos explicar

En cada visita de una persona con ELA, estimar qué se registrará primero en los próximos 3, 6 y 12 meses. El horizonte principal son 6 meses. El objetivo es facilitar una conversación informada sobre nutrición y respiración. El modelo estima señales registradas en ensayos. No establece una fecha óptima de gastrostomía ni recomienda una intervención.

## Estado y fuentes de verdad

- `app/app.py` y `app/motor.py` son el prototipo heredado de regresión logística multinomial en Streamlit y Plotly. La interfaz sirve de base. La inferencia antigua está pendiente de sustituir.
- `predict.py` contiene la API real, las claves, los límites y el orden de las categorías. `artifacts/model.ubj` contiene el XGBoost reducido M3. `artifacts/config.json` contiene el preprocesamiento y los umbrales. Reutiliza estos archivos sin reentrenar ni modificar los artefactos al trabajar en la interfaz.
- `data.py` define las variables, los eventos y la cohorte. `train.py` reproduce el entrenamiento. `README.md` documenta el modelo. `example.json`, `expected.json` y `test_model.py` sirven de referencia para comprobar la integración.
- La app debe poder predecir localmente sin los CSV de PRO-ACT. No leas datos clínicos ni dependas de `modelo_FINAL`, `results/`, `docs/` o rutas externas para arrancar. Usa ejemplos ficticios, alias y estado de sesión. Evita guardar o registrar datos identificativos y no los envíes a servicios externos.

## Contrato de entrada

Envía a `Model.predict` un diccionario con estas siete claves exactas. Usa números nativos de Python o `None` si falta el dato. Nunca reemplaces un ausente por cero. Rechaza una visita completamente vacía. Los límites de la API están en `predict.LIMITS`.

| Clave | Qué introducir o calcular |
|---|---|
| `edad` | Edad basal en años. |
| `meses_inicio` | Meses desde los primeros síntomas hasta la visita actual. Si el primer registro corresponde al mes 0, sumar a la duración inicial los meses transcurridos. Un mes equivale a 30,44 días. |
| `bulbar` | Q1 + Q2 + Q3, de 0 a 12. |
| `respiratoria` | Q10 + Q11, disnea y ortopnea, de 0 a 8. Excluir Q12. |
| `motora` | Q4 + Q6 + Q7 + Q8 + Q9, de 0 a 20. Excluir Q5. |
| `vc` | Porcentaje previsto de FVC más reciente en 90 días. Si no hay FVC válida, usar SVC de esa ventana. Rango 10–200. Introducir 70 para el 70 %. |
| `cambio_peso` | 100 × (peso actual / primer peso válido − 1). Una pérdida del 6 % se escribe −6. Último peso de hasta 60 días, en kg, rango 20–300. Si falta referencia o el cambio supera ±30 %, usar `None`. |

Calcula cada visita con datos disponibles hasta ese día. Si falta un ítem, deja ausente solo la subescala afectada. No infieras la función motora a partir del total. No reutilices puntuaciones respiratorias de 0–12 como si fueran de 0–8. Sexo, tipo de inicio, ΔFS, pendientes, IMC, fuerza de agarre y creatinina no son entradas del modelo. Los siete indicadores de ausencia y los dos términos de tiempo se generan internamente.

## Integración pendiente

1. Conserva las vistas «Neurólogo», «Paciente y familia» y «Sobre el modelo», la selección de ejemplos, las visitas, la evolución, el cuestionario, las curvas y el informe descargable. Revisa cada recorrido con los datos del nuevo modelo.
2. Convierte `app/motor.py` en un adaptador de `predict.Model` independiente de Streamlit. Elimina la dependencia de `results/modelo_coeficientes.json` y la lógica de coeficientes, logits, referencias y avisos del modelo anterior. Resuelve la importación de `predict.py` desde la raíz al arrancar Streamlit. Carga una instancia con `st.cache_resource` y conserva los datos de las personas solo en su sesión.
3. Actualiza el formulario directo, el de 12 ítems, el cuestionario y todos los ejemplos. Sustituye el total como entrada por `motora`. Mapea `meses_desde_inicio` a `meses_inicio` y `peso_pct_cambio` a `cambio_peso`. Usa casos ficticios que incluyan los campos reales o ausencias explícitas.
4. Comprueba elegibilidad **antes** de llamar al modelo. El modelo solo predice el primer evento. Si consta gastrostomía, Q3 ≤ 1, Q5b informado, asistencia ventilatoria o Q12 ≤ 3 en esta visita o en una anterior, deja de predecir desde esa visita. En la entrada directa, pregunta por antecedentes de ambas intervenciones. Mantén las predicciones históricas válidas. Identifica el cuestionario simplificado como tal.
5. Sustituye las contribuciones lineales del modelo antiguo. Hasta disponer de una explicación validada para el riesgo acumulado, muestra los datos utilizados y sus cambios. No atribuyas causalidad ni presentes las contribuciones a un logit mensual como explicación de la probabilidad acumulada. Retira módulos que dependan de resultados antiguos de voz, segundo evento o utilidad clínica.
6. Revisa también textos, leyendas, colores, unidades y exportación HTML. Evita instrucciones automáticas de adelantar una intervención. Los colores deben ir acompañados de texto y los controles deben funcionar con teclado. Escapa los valores introducidos al generar HTML.

## Salidas y umbrales

- `Model().predict(visita)` valida las entradas y devuelve `3m`, `6m` y `12m`. Para las curvas, tras validar, `modelo.risks([[visita[k] for k in FEATURES]])[0]` devuelve 12 filas × 5 columnas. La fila 0 corresponde al mes 1. Los resultados ya son acumulados. No volver a sumarlos.
- Orden de `predict.LABELS`: `sin_evento`, `gastrostomia`, `ventilacion`, `ambas`, `muerte`. Actualiza las antiguas claves `solo_gastrostomia`, `solo_vni` y `ambos` en todos los consumidores. «Ventilación» incluye invasiva. «Ambas» significa primera detección en la misma visita, sin conocer el orden real.
- Las cinco categorías son excluyentes y suman 100 % antes de redondear. Si muestras «ventilación antes o en la misma visita», suma `ventilacion + ambas` y preséntalo como resumen separado. Para «ventilación primero» usa solo `ventilacion`.
- Mostrar probabilidades por defecto. La etiqueta opcional de `thresholds=True` solo se aplica a 6 meses y se calcula en `predict.py`. No confundas esos cortes con el semáforo manual del prototipo. Evita presentarlos como límites clínicos validados. No reutilices la antigua afirmación sobre beneficio neto.

## Evidencia y comunicación

Se eligió XGBoost por combinar siete variables clínicas con discriminación similar a las alternativas de 14 variables. No se demostró superioridad estadística. PRO-ACT aporta 5.152 personas elegibles. La partición fue por paciente, sin validación cruzada. De 3.435 personas de desarrollo, 2.404 sirvieron para el ajuste y 1.031 para la validación interna de selección.

En la presentación usar la validación interna de desarrollo a seis meses sobre 4.844 visitas evaluables de 836 personas. AUC macro 0,823, AUC de gastrostomía primero 0,865, AUC de ventilación primero 0,761 y Brier multiclase 0,343. Estas AUC miden discriminación, no porcentaje de aciertos. La validación externa está pendiente.

El análisis separado de 1.717 pacientes del mismo PRO-ACT está en `holdout_interno/` y `evaluar_holdout.py`. Mantenerlo fuera de la presentación según la decisión del equipo. No atribuirle las métricas de desarrollo. No afirmar que existe validación externa.

## Entorno y verificación

Ejecutar desde `XGBoost_7v_model/`. El modelo se probó con Python 3.14. El archivo `requirements.txt` cubre el modelo. Al integrar la interfaz, añadir y verificar Streamlit y Plotly en dependencias reproducibles, por ejemplo en `requirements-app.txt` que incluya `-r requirements.txt`.

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python predict.py
python predict.py --umbrales
# Tras crear las dependencias de la app y adaptar el motor
python -m pip install -r requirements-app.txt
python -m streamlit run app/app.py --server.address localhost --server.port 8501
```

Antes de cerrar la adaptación:

- Comparar el adaptador y ambas vistas con `example.json` y `expected.json`. A seis meses deben mostrarse aproximadamente 35,5 % sin evento, 18,6 % gastrostomía, 27,5 % ventilación, 12,1 % ambas y 6,3 % muerte.
- Probar entradas ausentes, subescalas, cambio de peso, prioridad FVC/SVC, caducidad de medidas, eventos previos y que añadir una visita futura no cambia resultados anteriores.
- Verificar 3, 6 y 12 meses, suma de probabilidades y coherencia de las curvas. Probar altas, navegación, cuestionario e informe. Comprobar que no hay errores de ejecución ni referencias al motor logístico.
- Abrir `http://localhost:8501` con `playwright-cli`. Revisar capturas de escritorio y móvil, foco, contraste, texto cortado, desbordamientos y lectura de gráficos. Corregir y repetir. Informar de lo probado y cualquier limitación pendiente.

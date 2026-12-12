# Comparación de los tres modelos

Comentario técnico creado dentro de `modelo_zhip/` sin modificar las carpetas de los otros
modelos ni ningún archivo existente.

## Veredicto corto

- **Mejor modelo global: `modelo_DAVID_CLAUDE_OPUS`.**
- **Mejor producto clínico y la extensión más ambiciosa: `modelo_zhip/gastrostomia-als`.**
- **`modelo_THORIN_CODEX` es una reproducción independiente de David, prácticamente equivalente
  en métricas, pero con menos inferencia y menos validación complementaria.**

En otras palabras: no son tres diseños independientes. David y Thorin comparten el mismo diseño
(super-landmarking con regresión logística multinomial); zhip es el único diseño realmente
distinto (multistate con LightGBM).

## Qué se ha comparado

### Cohorte y diseño

| | David | Thorin | zhip |
|---|---|---|---|
| Pacientes | 5.152 | 5.152 | 6.144 |
| Landmarks | 37.190 | 37.190 | 53.705 (37.395 en estado 0) |
| Filas de entrenamiento | 234.978 landmark-mes | 234.978 landmark-mes | 255.293 persona-mes (solo estado 0) |
| Modelo | MNLogit super-landmark, 12 meses | MNLogit/L2 super-landmark, 12 meses | LightGBM multistate, 24 meses |
| Estados | Un solo estado (primer evento) | Un solo estado (primer evento) | 4 estados: sin PEG/NIV, PEG, NIV, PEG+NIV |
| Predictores | ~15 variables clínicas interpretables | ~15 variables clínicas interpretables | 105 variables (clínicas, analíticas, NfL, grip, etc.) |
| Validación | 5 folds por paciente + bootstrap + IC 95 % | 5 folds por paciente | 5 folds GroupKFold por paciente |
| Calibración | Aalen-Johansen por deciles | Aalen-Johansen por deciles | Isotónica + IPCW; tablas por deciles |
| Extras | Robustez, DCA, subgrupos, Lizio, voz | App sencilla, comparación con David | App completa, what-if, contribuciones locales, subgrupos, DCA |

## Resultados comparables a 6 meses

Primera visita, validación cruzada por paciente. Para zhip se ha recalculado la primera visita
del estado 0 con el mismo criterio de casos/controles y Aalen-Johansen; no es un head-to-head
sobre exactamente los mismos folds, pero es la comparación más justa posible con los artefactos
publicados.

| Causa | David AUC | Thorin AUC | zhip AUC (primera visita) |
|---|---:|---:|---:|
| Solo gastrostomía | **0,843** | 0,841 | 0,805 |
| Solo VNI | 0,712 | **0,714** | 0,669 |
| Ambos | 0,793 | **0,800** | 0,731 |
| Muerte | 0,789 | **0,794** | 0,711 |
| Respiración antes o a la vez | 0,721 | **0,723** | 0,686 |

Si se usan **todas las visitas** del estado 0, zhip mejora y se acerca, pero sigue por debajo:

| Causa | David (todas) | Thorin (todas) | zhip (todas) |
|---|---:|---:|---:|
| Solo gastrostomía | **0,866** | 0,865 | 0,831 |
| Solo VNI | 0,744 | **0,745** | 0,704 |
| Ambos | 0,780 | **0,785** | 0,711 |
| Muerte | **0,833** | **0,833** | 0,757 |
| Respiración antes o a la vez | **0,751** | **0,751** | 0,712 |

## Calibración

A 6 meses, los tres están razonablemente calibrados. David y Thorin tienen errores por deciles
de **0,3–1,9 pp**; zhip, recalculado con Aalen-Johansen en primera visita, queda en
**0,6–2,3 pp**. La diferencia es pequeña y defendible.

A 12 meses cambia la historia: David y Thorin mantienen errores de **0,4–3,0 pp**, mientras que
zhip sube a **1,7–6,7 pp** en primera visita y **2,4–9,0 pp** usando todas las visitas. El motivo
principal es que zhip predice con hazards mensuales y una capa isotónica ajustada con IPCW, pero
esa capa no está optimizada para la incidencia observada por Aalen-Johansen a 12 meses. **No
debemos presentar la calibración de zhip a 12 meses como superior**: a 6 meses es competitiva; a
12 meses, David/Thorin son claramente mejores.

## ¿Por qué David es el mejor modelo global?

1. **Mejor discriminación en el escenario principal**: primera visita a 6 y 12 meses, en todas
   las causas.
2. **Mejor calibración a 12 meses**, que es donde zhip pierde.
3. **Inferencia completa**: odds ratios con errores estándar agrupados por paciente, intervalos
   de confianza y valores p. Thorin no los tiene porque tuvo que usar L2.
4. **Validación complementaria más completa**: sensibilidad de la ventana de muerte, robustez
   con la escala ALSFRS original, comparación con Lizio 2026, subgrupos, curvas de decisión y
   validación de la etiqueta de gastrostomía contra eventos adversos.
5. **Modelo explicable y estable**: pocos predictores clínicos, coeficientes interpretables y
   sin dependencia de 105 variables.
6. **Cumple mejor el criterio del proyecto**: `AGENT_CONTEXT.md` prioriza entender y explicar el
   modelo, no maximizar la métrica.

Limitaciones de David: no modela estados posteriores a PEG/NIV, no tiene app propia y su
evaluación principal es la primera visita. Es un modelo de primer evento, no un sistema
multistate completo.

## ¿Por qué zhip es el mejor producto clínico?

1. **Es el único que modela los cuatro estados**: sin PEG/NIV, solo PEG, solo NIV y PEG+NIV.
   Responde no solo “qué viene primero”, sino “qué viene después”.
2. **Predice a 24 meses**, no solo a 12, y actualiza la estimación en cualquier visita.
3. **App muy superior**: selección de paciente y visita, curvas CIF, what-if, contribuciones
   locales, simulación del siguiente paso, pestaña de equidad/validación y descarga.
4. **Cohorte más amplia**: 6.144 pacientes y 53.705 landmarks, frente a 5.152/37.190.
5. **Buen rendimiento a 6 meses en todas las visitas**: AUC 0,831 para PEG y 0,704 para NIV,
   competitivo aunque por debajo de David.
6. **Calibración isotónica y análisis de subgrupos**, con transparencia sobre las limitaciones.

Limitaciones de zhip: menor AUC en primera visita, peor calibración a 12 meses, 105 predictores
con riesgo de sobreajuste, sin validación externa y sin comparación formal contra Lizio ni
validación de la etiqueta con eventos adversos. El estado 1 (muerte tras PEG) incluso tiene un
AUC 0,702 inferior al baseline logístico 0,722; hay que decirlo.

## ¿Y Thorin?

Thorin es una **reproducción independiente y muy útil** del modelo de David: mismos 37.190
landmarks, mismo diseño y métricas casi idénticas. Su ventaja es que sirve como verificación
cruzada y tiene una app sencilla; su desventaja es que el `MNLogit` no convergió y usó L2, por lo
que perdió errores estándar, intervalos y valores p. No es mejor que David; es una confirmación
de que el diseño de David es reproducible.

## Recomendación

- **Para el modelo que se presenta como referencia científica: David.** Es el mejor validado,
  calibrado e interpretable.
- **Para la demo clínica y la extensión dinámica: zhip.** Es el mejor producto y el único que
  responde a la pregunta completa en todos los estados.
- **Para verificación: Thorin.** Útil como comprobación independiente, no como modelo principal.

Si hay que elegir **un solo modelo como “el mejor”**, la respuesta es
**`modelo_DAVID_CLAUDE_OPUS`**. Si el criterio es **“el mejor sistema para enseñar y usar en
consulta”**, la respuesta es **`modelo_zhip`**. Mezclar ambos sin una validación externa común
sería prematuro.

## Nota de honestidad metodológica

Esta comparación usa las métricas publicadas por cada carpeta y un recálculo aproximado de zhip
en primera visita. David y Thorin usan folds y cohorte propios; zhip usa otra cohorte y otra
definición de estados. Por tanto, las diferencias pequeñas (menos de ~0,02 AUC) no deben
interpretarse como superioridad real. Lo que sí es claro con los datos actuales: el diseño
super-landmark de David/Thorin discrimina y calibra mejor a 12 meses, mientras que zhip ofrece
más estados, más horizonte y una interfaz muy superior.

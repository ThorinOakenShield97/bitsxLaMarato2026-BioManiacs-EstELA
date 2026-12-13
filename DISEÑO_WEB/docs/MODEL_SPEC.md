# Contrato del modelo XGBoost M3 · 7 variables

Fuente del artefacto y su contrato: `XGBoost_7v_model/predict.py`, `artifacts/config.json`, `artifacts/model.ubj` y `CLAUDE.md`. La exportación JSON incluida en este portal se verifica por SHA-256 antes de habilitar predicciones.

## Objetivo

En cada visita elegible, estimar la distribución del primer evento registrado durante los próximos 3, 6 y 12 meses: seguir sin evento, gastrostomía, ventilación no invasiva (VNI), ambos tratamientos en la misma visita o muerte antes de los tratamientos. El horizonte máximo es 12 meses.

## Siete entradas en orden

1. `edad`: edad basal en años.
2. `meses_inicio`: meses desde el inicio de síntomas hasta la visita seleccionada; duración basal más días transcurridos / 30,44.
3. `bulbar`: Q1 + Q2 + Q3, rango 0–12.
4. `respiratoria`: Q10 + Q11, rango 0–8 (excluye Q12).
5. `motora`: Q4 + Q6 + Q7 + Q8 + Q9, rango 0–20 (excluye Q5).
6. `vc`: FVC más reciente en 90 días; si no existe, SVC en esa ventana; rango 10–200 %.
7. `cambio_peso`: 100 × (último peso válido en 60 días / primer peso válido − 1), kg, pesos de 20–300 kg; si el cambio supera ±30 %, queda ausente.

La edad y los meses desde el inicio se pueden dejar ausentes. Las mediciones ausentes se imputan con las medianas de entrenamiento y se añaden los indicadores de ausencia definidos por el artefacto. El modelo añade internamente los términos temporales `t` y `t²` para cada mes.

## Elegibilidad

El modelo estima solo el primer evento. Una visita no es elegible si en esa fecha o una anterior consta gastrostomía, Q3 ≤ 1, Q5b positivo, uso de VNI o Q12 ≤ 3. La elegibilidad es absorbente desde el primer evento.

## Inferencia

Para cada mes, se obtienen probabilidades de las cinco clases mediante softmax. La probabilidad acumulada de una causa se calcula multiplicando su probabilidad mensual por la supervivencia sin evento hasta el mes previo; `sin_evento` es la supervivencia restante. La suma de las cinco categorías es 1 en cada horizonte.

## Evaluación incluida

Evaluación interna en PRO-ACT a 6 meses: 4.844 visitas evaluables de 836 personas; AUC macro OvR 0,823, AUC de gastrostomía primero 0,865, AUC de ventilación primero 0,761 y Brier multiclase 0,343. La partición de selección se reutilizó para seleccionar variables y umbrales, por lo que las métricas pueden ser optimistas. No hay validación externa. Los resultados detallados están en `model/resultados/resumen_xgboost.json`.

## Ajuste experimental por centro

En **Datos de entrenamiento → Cargar datos o perfil JSON** se puede descargar una cohorte ficticia completa o cargar un archivo local de hasta 5 MiB. El ejemplo siguiente muestra una única fila para explicar la estructura. El ajuste requiere entre 20 y 5.000 personas.

```json
{
  "formato": "ela-m3-datos-1",
  "sintetico": true,
  "pacientes": [
    {
      "id": 1, "edad": 67, "meses_inicio": 12,
      "bulbar": 7, "respiratoria": 7, "motora": 11,
      "vc": 79, "cambio_peso": -7.1,
      "dias": 92, "evento": "solo_vni"
    }
  ]
}
```

- Sustituir todas las filas por datos del centro y cambiar `sintetico` a `false` para una cohorte real. El programa confía en esta declaración. Usar un entero correlativo único por persona y ningún identificador clínico.
- Seleccionar una visita elegible por persona antes del primer evento, con la misma definición de eventos y las siete variables derivadas del modelo. Solo usar información disponible hasta esa visita. Se admite `null` en variables ausentes, con las imputaciones de PRO-ACT. Los límites de cada entrada figuran en el manifiesto.
- `dias` es el tiempo positivo desde esa visita hasta el primer evento o la última observación. `evento` admite `solo_gastrostomia`, `solo_vni`, `ambos` (misma visita), `muerte` antes de tratamientos o `sin_evento` (seguimiento censurado). Las visitas de la demostración sin seguimiento etiquetado no sirven como cohorte de ajuste.

### Método y límites

Se mantienen fijos los árboles, el preprocesamiento y los términos temporales de XGBoost. Se entrenan hasta cuatro interceptos constantes por máxima verosimilitud multinomial sobre los meses observados en riesgo. Se usan intervalos de 30,44 días hasta 12 meses. Se incluye el mes del evento y se excluye el último intervalo incompleto al censurar. Los pacientes sin intervalos utilizables no cuentan para el mínimo de 20.

Para cada mes se suma el vector (0, δ₁, δ₂, δ₃, δ₄) a los márgenes originales antes del softmax. El ajuste proporcional iterativo iguala los recuentos esperados y observados de cada causa ajustable. Las causas con menos de 20 eventos mantienen δ=0, aunque sus probabilidades pueden cambiar por la normalización conjunta. Se rechazan ajustes sin convergencia o con |δ| > 1,5. Estos límites son controles del prototipo y no garantizan precisión.

El perfil agregado `ela-m3-perfil-1` guarda la huella SHA-256 del booster, el indicador sintético, el número de personas y los cuatro recuentos y desplazamientos en orden gastrostomía, VNI, ambos y muerte. La huella comprueba compatibilidad, no procedencia. No se admiten perfiles del modelo logístico. Al recargar se recupera PRO-ACT. El ejemplo sintético solo se activa en la demo.

La vista previa compara estimaciones para una visita. Para medir rendimiento se necesita una cohorte independiente de los pacientes usados en el ajuste. Las métricas publicadas del portal se refieren al modelo base.

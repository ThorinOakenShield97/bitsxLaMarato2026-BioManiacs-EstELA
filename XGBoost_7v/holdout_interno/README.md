# Test interno del XGBoost de siete variables

El modelo congelado se ajustó con 2.404 pacientes y se seleccionó con 1.031. Se evaluó en otros 1.717 pacientes de PRO-ACT. Ese test ya se había consultado en la comparación de los modelos originales. La evaluación es interna y exploratoria. No acredita rendimiento en otras poblaciones.

Desde XGBoost_7v_model ejecutar `python evaluar_holdout.py /ruta/2026_07_28_PROACT_ALL_FORMS` con las dependencias del proyecto. Se comprueba la huella de partición y se conservan los cortes publicados en artifacts/config.json. No se reentrena el modelo.

| A seis meses | Primera visita | Todas las visitas en riesgo |
|---|---:|---:|
| Personas evaluables | 1.400 | 1.400 |
| Visitas evaluables | 1.400 | 8.080 |
| AUC macro | 0,767 | 0,802 |
| AUC gastrostomía primero | 0,824 | 0,855 |
| AUC ventilación primero | 0,752 | 0,752 |
| Brier multiclase | 0,306 | 0,348 |
| F1 macro con umbrales experimentales | 0,326 | 0,364 |

La evaluación dinámica incluye la primera visita y los controles posteriores en riesgo. Cada visita cuenta una vez. Los pacientes con más visitas pesan más. Las dos poblaciones de visitas difieren y la comparación no mide por sí sola el beneficio de actualizar la predicción. A seis meses 317 pacientes no tienen desenlace observable desde la primera visita. Los censurados no se clasifican como personas sin evento.

Las métricas usan ponderación inversa de censura marginal (IPCW) y la AUC compara cada clase frente al resto. Los IC del 95 % se calculan con 2.000 remuestreos por paciente, recalculando los pesos con predicciones fijas. Los recuentos en reglas y matrices son observados sin ponderar. Las alertas con evento incluyen avisos cuyo tipo fue incorrecto. Los cortes se seleccionaron en la primera visita de validación y se aplicaron sin cambios. Las definiciones de eventos y limitaciones están en el README del modelo.

- metricas.csv incluye AUC, Brier y F1 por máxima probabilidad para 3, 6 y 12 meses.
- ic_6m.csv recoge los intervalos de confianza.
- clases_6m.csv compara riesgo medio y frecuencia por clase, con precisión media (AP).
- reglas_6m.csv y matrices_6m.csv detallan las decisiones con y sin umbrales.

# Comparación de los tres modelos

Revisión documental de resultados y código publicados en las carpetas de David y Zhip, y de
los resultados disponibles en este modelo. Las otras dos carpetas se consultaron en modo lectura
y no se modificaron. Las métricas se reproducen de sus informes/artefactos; no son una evaluación
armonizada nueva, por lo que las cifras solo son directamente comparables cuando coinciden
población, landmark, desenlace y horizonte.

## Resumen

| Aspecto | THORIN_CODEX | DAVID_CLAUDE_OPUS | modelo_zhip/gastrostomia-als |
|---|---|---|---|
| Cohorte principal | 5.152 pacientes ALSFRS-R; 37.190 landmarks | 5.152 pacientes ALSFRS-R; 37.190 landmarks | 6.144 pacientes con Q3 y R3 disponibles; 53.705 landmarks candidatos |
| Diseño | Super-landmark, 5 salidas y riesgos competitivos; multinomial (MNLogit, con respaldo L2) | Mismo diseño y muestra; multinomial con errores agrupados cuando converge | Multistado mensual, LightGBM por estado (0–3), CIF hasta 24 meses |
| Validación interna | 5 folds por paciente; predicciones OOF; IC AUC por bootstrap de paciente; Aalen–Johansen | 5 folds por paciente, mismos folds que Codex; IC AUC bootstrap; Aalen–Johansen | GroupKFold por paciente; OOF, complete-case/IPCW, calibración isotónica cruzada, DCA y subgrupos |
| Evolución temporal | Una predicción por visita disponible; covariables fijas en cada horizonte de 12 m | Igual; además compara el modelo persona-mes congelado | Una predicción por visita y estado; variables clínicas e historia hasta t0; 24 m |
| Estados posteriores a PEG/VNI | No modela el evento siguiente una vez que ocurre el primer tratamiento | No en el modelo principal; análisis adicional opcional | Sí: estado PEG→VNI/muerte, VNI→PEG/muerte, PEG+VNI→muerte |
| Interfaz | Streamlit, riesgos CIF a 3/6/12 m | Streamlit, explicaciones clínicas, utilidad y perfil paciente/familia | Streamlit, curvas a 24 m, escenarios, contribuciones LightGBM y panel de equidad |

## Rendimiento reportado en puntos comparables

Primera visita, cohorte principal de Codex/David, CV por paciente. Cada AUC usa casos y controles
con estado conocido al horizonte; el riesgo observado usa Aalen–Johansen. Las diferencias de
centésimas no establecen superioridad.

| Desenlace | Horizonte | Codex AUC (IC 95 %) | David AUC (IC 95 %) | Codex predicho/observado | David predicho/observado |
|---|---:|---:|---:|---:|---:|
| Solo gastrostomía | 6 m | 0,841 (0,814–0,865) | 0,843 (0,817–0,867) | 5,8 / 5,2 % | 5,8 / 5,2 % |
| Solo VNI | 6 m | 0,714 (0,689–0,736) | 0,712 (0,687–0,734) | 12,1 / 10,5 % | 12,0 / 10,5 % |
| Ambos | 6 m | 0,800 (0,754–0,841) | 0,793 (0,749–0,837) | 1,5 / 1,2 % | 1,6 / 1,2 % |
| Muerte | 6 m | 0,794 (0,739–0,849) | 0,789 (0,727–0,851) | 1,2 / 1,1 % | 1,2 / 1,1 % |
| Respiración antes o a la vez | 6 m | 0,723 (0,700–0,743) | 0,721 (0,699–0,742) | 13,6 / 11,7 % | 13,6 / 11,7 % |
| Solo gastrostomía | 12 m | 0,822 (0,799–0,841) | 0,824 (0,803–0,843) | 12,6 / 12,4 % | 12,6 / 12,4 % |
| Solo VNI | 12 m | 0,705 (0,684–0,724) | 0,705 (0,684–0,722) | 24,7 / 24,1 % | 24,7 / 24,1 % |
| Ambos | 12 m | 0,706 (0,667–0,744) | 0,704 (0,663–0,742) | 3,4 / 3,4 % | 3,3 / 3,4 % |
| Muerte | 12 m | 0,735 (0,698–0,779) | 0,742 (0,701–0,783) | 3,0 / 2,8 % | 3,1 / 2,8 % |
| Respiración antes o a la vez | 12 m | 0,711 (0,691–0,732) | 0,712 (0,691–0,732) | 28,1 / 27,4 % | 28,0 / 27,4 % |

David y Codex son prácticamente equivalentes en discriminación y calibración en la muestra común.
David aporta más análisis ya ejecutados (sensibilidad de desenlaces, subgrupos, utilidad clínica,
etiquetas y voz), y en MNLogit convergente ofrece errores estándar agrupados. Codex tiene respaldo
L2 cuando la matriz es singular, pero entonces sus coeficientes no tienen IC/p inferenciales.

### Zhip: rendimiento publicado

Zhip usa 6.144 pacientes, selección por disponibilidad conjunta de Q3/R3, horizonte primario de
180 días y endpoints por estado. Su README informa para estado 0 AUC 0,831 PEG primero, 0,704 VNI
primero, 0,809 cualquier PEG y 0,713 cualquier VNI. Frente a una logística base con cinco
variables (edad, bulbar, FVC, ALSFRS total y tiempo desde inicio), los aumentos reportados son
pequeños para PEG y más claros para VNI (base 0,618 frente a 0,704 para VNI primero). El informe
también publica AUC tras calibración isotónica, análisis IPCW, subgrupos y curvas de decisión.

El AUC PEG primero (0,831) y VNI primero (0,704) queda cerca del rango Codex/David a seis meses
(0,84 y 0,71). No se puede concluir que uno supere al otro: Zhip incluye más pacientes y exige
Q3/R3 observables, su estado de entrada y categorías no coinciden exactamente, usa otro conjunto
de variables y modelo, e informa tablas/artifacts que no comparten todos el mismo estimando
(complete-case, IPCW y riesgos calibrados). Sus resultados a 24 meses y transiciones posteriores
responden preguntas adicionales, no cubiertas por el endpoint de primer evento Codex/David.

## Diferencias metodológicas que afectan la lectura

- **Etiquetas y observabilidad:** Codex/David trabajan en la muestra ALSFRS-R principal y definen
  el primer evento con seguimiento intervalar. Zhip construye landmarks donde Q3 y R3 constan.
  Las etiquetas representan tratamientos/criterios registrados en PRO-ACT, no el momento de
  necesidad clínica.
- **Horizonte y estructura:** Codex/David limitan el principal a 12 meses y estiman cinco salidas
  de primer evento. Zhip modela transiciones entre estados y llega a 24 meses, con menos sujetos
  para algunos estados.
- **Predictores:** Codex/David priorizan un conjunto clínico pequeño e interpretable. Zhip usa
  alrededor de 105 variables (historia ALSFRS-R, FVC/SVC, peso, dinamometría, NfL y analíticas,
  entre otras), dando más capacidad predictiva potencial a costa de mayor dependencia de
  disponibilidad, transportabilidad y explicabilidad.
- **Censura y métricas:** Codex/David reportan AUC de casos/controles evaluables e incidencia AJ.
  Zhip añade IPCW y calibración cruzada. Codex ya incorpora AUC/Brier IPCW para el landmark basal,
  con G(t) aprendido dentro del train de cada fold y pesos limitados a 20; todavía es un análisis
  puntual sin IC y no se extiende a landmarks repetidos. Estas métricas deben armonizarse antes de
  ponerlas en una clasificación única. El Brier bruto de los JSON de Zhip no debe compararse
  directamente con el Brier calibrado ni con métricas de otro denominador.
- **Calibración:** Codex/David muestran buena calibración global OOF a 6/12 meses, pero en
  subgrupos hay desviaciones (David: ninguna supera 5 pp en la revisión reportada). Zhip añade una
  calibración isotónica; debe conservarse solo si se confirma mejora en OOF externo/interno sin
  degradar discriminación ni extremos clínicamente relevantes.
- **Utilidad y explicabilidad:** David ofrece análisis de decisión clínica y una app con flujo
  paciente/familia. Zhip enseña contribuciones locales de LightGBM y análisis de equidad. Codex
  tiene una interfaz sencilla y debería incorporar gradualmente avisos transparentes y calibración
  por subgrupos antes de añadir más variables.

## Mejoras priorizadas para Codex

1. Añadir la advertencia visible cuando falta ΔFS: la validación de David encuentra AUC VNI de
   aproximadamente 0,56 a 12 meses en ese subgrupo frente a cerca de 0,70 global; ya está añadida
   en la app Codex y afecta a VNI, ambos y respiración antes o a la vez.
2. Preservar el modelo parsimonioso como referencia y comparar nuevas variables (voz, NfL u otras)
   en ablaciones por paciente y con folds fijos. Aceptar una ampliación solo si no empeora los
   desenlaces y horizontes prespecificados, calibración y subgrupos; reportar IC de diferencias.
3. La primera versión de AUC/Brier IPCW ya está implementada como sensibilidad. Próximo paso:
   añadir IC por bootstrap de paciente y una evaluación de calibración IPCW, además de revisar el
   supuesto de censura independiente y la estabilidad de los pesos antes de usarla como métrica
   principal.
4. Importar de los otros proyectos la auditoría de subgrupos y utilidad clínica a los mismos folds,
   sin convertir curvas de decisión retrospectivas en recomendaciones automáticas.
5. Prioridad de mayor valor: validación externa estricta en ASSESS ALL ALS y prueba de transporte
   voz→bulbar. La comparación VOC-ALS de David muestra caída de AUC de gastrostomía a 12 meses de
   0,824 a alrededor de 0,68 al sustituir bulbar por voz; por tanto la voz no debe sustituir hoy
   las medidas ALSFRS-R.

## Fuentes locales

- `../results/metricas.md`, `../results/metricas_modelo_mensual.md` y `../results/sensibilidad_ventana_muerte.md`.
- `../../modelo_DAVID_CLAUDE_OPUS/README.md`, `../../modelo_DAVID_CLAUDE_OPUS/results/robustez.md`, `../../modelo_DAVID_CLAUDE_OPUS/results/utilidad.md` y `../../modelo_DAVID_CLAUDE_OPUS/results/voz.md`.
- `../../modelo_zhip/gastrostomia-als/README.md`, `../../modelo_zhip/gastrostomia-als/REPORT.md` y `../../modelo_zhip/gastrostomia-als/artifacts/metrics_state0.json`.

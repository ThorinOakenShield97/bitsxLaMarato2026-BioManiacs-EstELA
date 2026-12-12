# Contexto y ruta de trabajo: validación externa y VOC-ALS

## Portal web Codex: estado y límites de implementación

La interfaz del portal está en `app/web/` y la hoja de ruta de producto está en
[`docs/ruta_implementacion_portal_web.md`](docs/ruta_implementacion_portal_web.md). El prototipo
funciona como web estática en castellano/catalán. El siguiente hito es verificar el port JavaScript
del motor con las referencias sintéticas de `modelo_FINAL/web/`; hasta entonces debe conservar el
aviso de prototipo y no presentarse como herramienta clínica validada.

Para el portal, `modelo_FINAL/web/model/modelo_web.json`, su checksum, la especificación y el motor
son referencias de solo lectura. El JSON y checksum se pueden copiar a `modelo_THORIN_CODEX/results/`
para alimentar nuestra app; no se edita `modelo_FINAL/` ni las carpetas de los compañeros. No
copiar datos por paciente, audios ni referencias con información identificable.

Este archivo guía el trabajo futuro **solo dentro de `modelo_THORIN_CODEX/`**. Los modelos de
David y Zhip son referencias en modo lectura; no editar sus archivos ni sus artefactos. No copiar
datos clínicos, audios, tablas por participante, residuos ni modelos derivados a Git. Mantener como
modelo de referencia el super-landmark actual (5 desenlaces competitivos, horizonte máximo 12 m,
CV agrupada por paciente); cualquier ampliación debe compararse con él en los mismos pacientes y
folds.

## Objetivos y criterio de no regresión

1. Estimar rendimiento fuera de PRO-ACT sin reentrenar ni reajustar el modelo durante la
   evaluación externa.
2. Comprobar si la voz puede aportar información sobre la función bulbar y mejorar o preservar
   predicciones cuando se use en una visita real.
3. **No sustituir ni desplegar una variante que empeore el modelo de referencia.** Medir el cambio
   pareado por paciente en AUC y su IC, Brier/IPCW-Brier, calibración (intercepto, pendiente,
   incidencia observada y curvas), sensibilidad en el grupo de bulbar grave y utilidad. La regla de
   aceptación y márgenes clínicos se deben fijar antes de mirar los resultados. Si una variante no
   demuestra no inferioridad en los endpoints predefinidos, conservarla como experimento y usar el
   modelo de referencia.

## Fase 1: preparar y auditar la cohorte externa

La prioridad es ASSESS ALL ALS / ASSESS. Su portal describe un dataset clínico longitudinal con
ALSFRS-R y visitas de seguimiento; los datos de voz/speech se publican como dataset aparte y
requieren solicitudes de acceso separadas. Ver [ASSESS ALL ALS Clinical Dataset en Synapse](https://www.synapse.org/Synapse:syn69694463),
[tabla ALSFRS-R del estudio ASSESS](https://www.synapse.org/Synapse:syn68905760) y
[ASSESS ALL ALS Speech Dataset](https://ampals.synapse.org/Explore/Datasets/DetailsPage?id=76965568).
La disponibilidad de FVC/SVC, muerte, PEG y VNI con fechas/visitas y la autorización del equipo
debe confirmarse al obtener el diccionario y la aprobación de acceso; no asumir que las columnas
PRO-ACT existen con igual definición.

Pasos:

1. Obtener la aprobación Synapse y las condiciones/consentimiento institucionales. Registrar la
   versión, diccionario, periodo de reclutamiento, población, exclusiones y limitaciones de uso.
2. Revisar solo diccionarios, nombres/tipos de campos y muestras mínimas necesarias. Mantener
   datos originales fuera del repositorio y no mostrar IDs ni filas clínicas en logs.
3. Crear un adaptador privado bajo `modelo_THORIN_CODEX/src/` que transforme campos externos a un
   contrato documentado de visitas longitudinales: sujeto, tiempo, ALSFRS-R, FVC/SVC, peso,
   covariables basales, criterios de PEG/VNI y muerte/censura. Los nombres de variables externos
   no se pasarán directamente al predictor sin validar unidades y significado.
4. Armonizar criterios del evento y orden temporal con el modelo congelado. Comparar ventanas de
   detección y criterios alternativos si PEG/VNI no se registran como en PRO-ACT. No reetiquetar
   resultados ambiguos como ausencia de evento.
5. Ejecutar predicción externa sin recalibrar: respetar coeficientes, imputación, transformaciones,
   horizonte y codificación guardados en `results/modelo_coeficientes.json`. Evaluar por paciente
   a 6 y 12 meses con AUC (casos/controles evaluables e IPCW si procede), Brier IPCW, calibración
   de riesgos competitivos, incidencias AJ/CIF y subgrupos; dar IC por bootstrap de paciente.
6. Documentar fallos de transporte: riesgo basal, diferencias en visitas (ASSESS puede tener otra
   periodicidad), disponibilidad, censura, criterios terapéuticos y población. Reportar la
   validación sin ajuste como resultado primario. Si se propone recalibración local, presentarla
   como análisis secundario que exige un conjunto local separado para calibración y otro para
   evaluación; nunca recalibrar y evaluar sobre las mismas personas.
7. Añadir solo resultados agregados y código sin datos protegidos dentro de esta carpeta. No
   afirmar validación si las definiciones no se pueden armonizar.

## Fase 2: comprobar la vía VOC-ALS

El artículo del conjunto describe 153 participantes (102 ELA y 51 controles), ocho grabaciones de
voz por participante, y variables clínicas de disartria; por privacidad, la descarga pública se
limita a tareas de vocal sostenida y diadococinesia. Las grabaciones son transversales, no una
serie longitudinal por persona. Fuente: [Dubbioso et al., *Scientific Data* 2024](https://www.nature.com/articles/s41597-024-03597-2).
La voz no mide directamente el dominio ALSFRS-R bulbar (habla, salivación, deglución), y la
cohorte pequeña italiana no representa sin más a PRO-ACT ni ASSESS.

Ya existe una prueba exploratoria independiente en la carpeta de David. En sus informes se
entrenó ridge para estimar la subescala bulbar con validación repetida por persona (102 personas;
solo 9 con bulbar ≤ 6), y se simuló la sustitución en Codex/David con residuos OOF: MAE alrededor
de 1,68 puntos y AUC de gastrostomía a 12 m cae de 0,824 a cerca de 0,68. Eso indica que **VOC-ALS
por sí solo no justifica sustituir ALSFRS-R**. Consultar sus agregados en modo lectura; no copiar
sus datos por sujeto ni el modelo derivado.

Ruta propuesta para Codex:

1. **Permisos y reproducibilidad.** Confirmar acceso y condiciones de uso para audios, metadatos,
   código y modelos derivados con Synapse/IDIBELL. El artículo identifica licencia/condiciones;
   no publicar audios, características individuales, residuos OOF, parámetros/modelo de voz o
   salidas que permitan reconstruir registros hasta confirmar que se permite. Citar el trabajo.
2. **Repetir la auditoría sin reusar folds.** Crear implementación propia solo si está autorizada;
   excluir controles sanos del entrenamiento de bulbar; separar siempre por persona; fijar antes
   las características, transformaciones y el baseline `media de train`; usar CV anidada o reservar
   una evaluación final para evitar optimismo al escoger variables/alpha. Reportar MAE, sesgo,
   Spearman, intervalos y sensibilidad/especificidad en bulbar ≤ 6, en especial por la escasez de
   casos graves.
3. **Validación del mapa voz→bulbar.** Verificar cómo se mide la subescala clínica, idioma,
   calidad del audio, dispositivo, frecuencia de muestreo y momento respecto a ALSFRS-R. Tratar
   características conectadas como no disponibles si no hay sus audios originales para reproducir
   la misma receta. No equiparar controles sanos con pacientes con habla preservada.
4. **Prueba de degradación conservadora.** Con predicciones OOF de voz, perturbar solo la subescala
   bulbar observada y volver a calcular CIF con el JSON de referencia, manteniendo las otras
   covariables idénticas. Hacer sensibilidad por gravedad y por amplitud del error, sin recalcular
   las pendientes/ΔFS con información futura. Comparar por bootstrap pareado. Esta simulación
   cuantifica el coste de sustituir bulbar, pero no demuestra utilidad longitudinal.
5. **Preferir voz como dato complementario.** Si la calidad/no inferioridad de sustitución falla,
   evaluar (a) aviso de cambio de voz para pedir revisión clínica y (b) predictor extendido que
   añade voz, siempre con predicción OOF. El baseline sin voz permanece disponible. No usar la voz
   para bajar artificialmente el riesgo cuando falta ALSFRS-R ni para recomendar tratamientos.
6. **Prueba realmente dinámica.** Para usar voz entre visitas hacen falta grabaciones repetidas
   enlazables con ALSFRS-R y tratamientos/seguimiento. Solicitar ASSESS Speech y su diccionario de
   enlace aparte; confirmar que sus timestamps y variables clínicas permiten validar una visita
   futura con datos anteriores. VOC-ALS, al tener una sesión por persona, no puede probar la
   trayectoria voz→deterioro ni el aviso longitudinal.
7. **Regla de avance.** Solo añadir voz a la app/modelo de uso exploratorio si una cohorte externa
   con ambos tipos de medición demuestra calibración aceptable y no inferioridad preespecificada
   para gastro/VNI/respiración, incluidos casos bulbares graves y grupos relevantes. Si no alcanza
   el criterio, conservar la versión sin voz y reportar la voz como investigación no validada.

## Fase 3: evaluación conjunta y entregables

- Congelar baseline, folds, definiciones, variables y métricas antes del análisis.
- La evaluación interna ya incluye AUC/Brier IPCW a 6/12 meses para el landmark basal, con curva de
  censura aprendida dentro de cada train-fold. Antes de decidir modelos con ella, añadir IC por
  bootstrap paciente, sensibilidad a la truncación de pesos y calibración IPCW; no mezclar con las
  métricas AJ/complete-case en una única cifra.
- Comparar baseline Codex, baseline + medida vocal y (solo como sensibilidad) sustitución de
  bulbar por predicción vocal, en las mismas personas/landmarks.
- Mantener una partición externa intocable; cualquier selección de características, hiperparámetros
  o calibración ocurre dentro del train correspondiente.
- Entregar `docs/validacion_externa.md`, `docs/voz_modelo.md` y scripts reproducibles dentro de
  esta carpeta. Resultados versionados solo agregados; ficheros individuales en `data/processed/`
  local e ignorados. Registrar decisiones de privacidad y acceso.
- Hasta cumplir los criterios anteriores: modelo PRO-ACT actual como referencia, aviso de ΔFS
  ausente visible en la app, y ninguna sustitución automática por voz.

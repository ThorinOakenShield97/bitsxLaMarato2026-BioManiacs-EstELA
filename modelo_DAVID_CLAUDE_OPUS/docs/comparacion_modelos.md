# Comparación de los tres modelos del repo

Fecha: 12-12-2026. Modelos comparados:
- **David**: `modelo_DAVID_CLAUDE_OPUS/`
- **Thorin**: `modelo_THORIN_CODEX/`
- **zhip**: `modelo_zhip/gastrostomia-als/`

Referencia: `AGENT_CONTEXT.md`.

**Método.** Se han leído el código, los resultados y las apps de las tres carpetas, sin modificar
nada de los compañeros. Para comparar el rendimiento en la **misma población**, se han evaluado
las predicciones fuera de fold (OOF) de David y de zhip con el código de evaluación de David
(`03_modelo_landmark.py`) sobre los mismos pacientes:
- landmark = primera visita de la muestra principal de David: 5.152 pacientes, que coinciden
  todos con un landmark de estado 0 de zhip el mismo día;
- etiquetas de David;
- AUC con IC 95 % por bootstrap pareado de pacientes (500 réplicas);
- calibración frente a Aalen-Johansen.

El script de evaluación está fuera del repo, en el scratchpad de la sesión. Thorin no se ha
ejecutado: usa la misma tabla de landmarks, los mismos folds (semilla 42) y el mismo código de
evaluación que David, así que sus métricas publicadas ya son de la misma población.

---

## ⚠️ Cumplimiento: dos problemas que hay que resolver antes de nada

| Gravedad | Hallazgo | Dónde |
|---|---|---|
| **Crítica** | El archivo `Marenostrum_password` **está versionado en git** (commit `205fe4b`) y **subido a `origin/main`** (GitHub). El `.gitignore` no lo protege porque ya estaba añadido. No se ha abierto su contenido. | raíz del repo |
| **Crítica** | **Datos por paciente derivados de PRO-ACT versionados y subidos a `origin/main`**: 12 parquet con una fila por paciente, visita o landmark (`visits`, `static`, `events`, `landmarks` con 53.705 filas y 130 columnas clínicas, `person_period_state0-3`, `oof_state0-3`; unos 37 MB) y `models/calibrators.pkl`. El patrón `data/` del `.gitignore` no cubre `artifacts/`. | `modelo_zhip/gastrostomia-als/artifacts/` |
| **Alta** | La **app de zhip carga `artifacts/landmarks.parquet`** y ofrece como "pacientes de ejemplo" visitas reales de PRO-ACT. Publicada, mostraría datos de pacientes reales. | `modelo_zhip/gastrostomia-als/app.py` |
| Media | `calibrators.pkl` es un pickle: los umbrales de la calibración isotónica se derivan de predicciones individuales, y cargar pickles de terceros puede ejecutar código. Los modelos LightGBM (`state*.txt`) solo contienen cortes de los árboles; el riesgo es menor. | `modelo_zhip/.../models/` |
| Baja | Rutas absolutas de otra máquina (`/home/zhipeng/...`) en `config.py`, `run_pipeline.sh`, `README.md` y `REPORT.md`. | `modelo_zhip` |
| — | David y Thorin no tienen ningún parquet, pkl ni CSV con datos por paciente en git. En David, las características de voz por persona y `modelo_voz.json` están solo en `data/processed/` (ignorado), según las condiciones de VOC-ALS. | — |

**Pasos acordados (los gestiona David con el equipo):**
1. **Contraseña:** cambiarla ya en MareNostrum. Al estar en GitHub, hay que darla por comprometida aunque luego se borre.
2. Quitar del índice, sin borrar los archivos locales:
   `git rm --cached Marenostrum_password modelo_zhip/gastrostomia-als/artifacts/*.parquet modelo_zhip/gastrostomia-als/artifacts/models/calibrators.pkl`
3. Añadir al `.gitignore`: `*.parquet`, `*.pkl` y `**/artifacts/*.parquet`. `Marenostrum_password` ya está.
4. `git rm --cached` no borra el historial. **Publicar después en un repo nuevo sin historial**, por ejemplo con un único commit inicial a partir de una copia limpia. Después, archivar o hacer privado el repo actual. Hasta entonces, evitar que el repo sea público.
5. App de zhip: sustituir los "pacientes de ejemplo" por casos inventados o por entrada manual antes de cualquier publicación.

---

## 1. Tabla comparativa (puntuación 1-5)

| Criterio | David | Thorin | zhip |
|---|---|---|---|
| **1. Pregunta y salidas** | **4**: 5 categorías (solo gastrostomía, solo VNI, ambas, muerte, nada), P(respiración antes o a la vez), dinámico por visita (landmarks), 3/6/12 meses. No modela el evento siguiente. | **4**: idéntico a David (mismo diseño). | **5**: multiestado (0 → gastrostomía/VNI/ambas/muerte; 1 → VNI/muerte; 2 → gastrostomía/muerte; 3 → muerte). Dinámico, hasta 24 meses, predice "qué viene después". |
| **2. Datos y etiquetas** | **5**: definiciones de AGENT_CONTEXT, exclusiones documentadas (TRIPOD), validación de la etiqueta frente a eventos adversos, muerte ≤ 30 días con sensibilidad a 60 y 90, reloj desde el inicio de síntomas. | **4**: usa las tablas y etiquetas de David (sus 02 y 04 son copia literal); no incluye el 01, así que depende de los datos de David. | **3**: mismas definiciones de gastrostomía y VNI, pero **la muerte cuenta a cualquier distancia de la última visita** (`t_censor = max(última visita, muerte)`), contra la decisión 7; da por hecho que en ese hueco no hubo gastrostomía ni VNI. Usa `days_since_first_visit` (reloj desde la entrada al ensayo). |
| **3. Rigor (fugas, partición, ausentes)** | **5**: partición por paciente, asserts de no fuga (R3 > 3, Q3 > 1 y Q5b vacío en todos los landmarks), visita del evento excluida, imputación y medianas solo con train, indicadores de ausente. | **4**: igual que David; añade un respaldo L2 si MNLogit falla. | **4**: GroupKFold por paciente; uniones de mediciones solo hacia atrás; Q3 y R3 entran solo con valores previos al evento. Ausentes tratados de forma nativa por LightGBM. Pendientes de dos puntos con ≥ 7 días (ruidosas). |
| **4. Método e interpretabilidad** | **5**: regresión logística multinomial en tiempo discreto, unas 20 variables clínicas, OR por unidades clínicas con IC agrupados por paciente; explicable al neurólogo. | **3**: mismo modelo, pero su ajuste final usó L2 (alpha 0,1): OR puntuales sin IC ni p. | **3**: LightGBM con unas 85 variables (ítems, laboratorio, neurofilamentos, fuerza de prensión…) y contribuciones locales (`pred_contrib`). Potente, pero difícil de explicar como efectos. La capa isotónica rompe la coherencia de las CIF. |
| **5. Resultados (misma población)** | **4**: buena calibración (12 m: solo VNI 24,7 % frente a 24,1 %); AUC de gastrostomía 0,82–0,84 y de VNI 0,71. | **4**: prácticamente igual que David (diferencias ≤ 0,01). | **4**: **mejor discriminación de VNI y respiración** (+0,04 a 6 meses y +0,02 a 12 meses, significativo) e igual en gastrostomía; calibración sin la capa isotónica buena salvo la muerte (sobreestimada por su definición). La versión isotónica se descalibra a 12 meses. |
| **6. Validaciones extra** | **5**: sensibilidad solo gastrostomía (8.892 pacientes), subgrupos, Lizio AF-PM, curva de decisión con Aalen-Johansen, ventana de muerte, voz (VOC-ALS) con degradación, comprobaciones de etiquetas. | **3**: ventana de muerte y Lizio con Brier; sin subgrupos, curva de decisión ni voz. | **4**: curva de decisión, calibración por subgrupos, métricas con IPCW y Brier, baseline logístico; sin Lizio ni voz. |
| **7. App** | **4**: dos perfiles (neurólogo / familia), semáforo, pictograma, cuestionario conversacional, evolución entre visitas, avisos (falta ΔFS, fuera de rango, no aplica), motor probado frente a 03 (< 1e-9). Solo usa el JSON. No probada en navegador real; la redacción del ALSFRS-R es simplificada. | **2**: formulario de una visita que reproduce el diseño; ΔFS y pendientes a mano; sin tests, avisos ni vista para familia. | **3**: muy completa (qué pasaría si, siguiente paso, contribuciones, validación y equidad), en catalán. Pero **carga datos reales de pacientes** y modelos pickle; no publicable tal cual. |
| **8. Reproducibilidad y cumplimiento** | **4**: README con orden y tiempos, rutas relativas a cada script, datos fuera de git, condiciones de VOC-ALS respetadas. Depende de los datos locales; el test necesita `data/processed`. | **2**: sin script 01; apunta a `modelo_THORIN_CODEX/data/processed`, que no existe; el README dice otra ruta. No reproducible sin la carpeta de David. | **1**: datos por paciente subidos a GitHub, app que lee datos reales, rutas absolutas de otra máquina. El pipeline en sí es claro (`run_pipeline.sh`). |

### Rendimiento en la misma población (primera visita, 5.152 pacientes, etiquetas de David)

AUC [IC 95 %]; diferencia frente a David [IC 95 % pareado]; predicho / observado (Aalen-Johansen).
"zhip" = CIF del multiestado sin calibrar; "zhip-iso" = con la capa isotónica (la muerte no tiene
versión calibrada).

| H | Desenlace | Casos | David | zhip | zhip − David | zhip-iso | Pred./obs. David | Pred./obs. zhip | Pred./obs. zhip-iso |
|---|---|---|---|---|---|---|---|---|---|
| 6 m | Solo gastrostomía | 272 | 0,843 [0,817–0,867] | 0,852 [0,827–0,876] | +0,008 [−0,001; 0,020] | 0,845 | 5,8 / 5,2 % | 5,7 / 5,2 % | 4,5 / 5,2 % |
| 6 m | Solo VNI | 566 | 0,712 [0,687–0,734] | 0,752 [0,730–0,772] | **+0,039 [0,025; 0,056]** | 0,748 | 12,0 / 10,5 % | 11,5 / 10,5 % | 9,2 / 10,5 % |
| 6 m | Ambas | 68 | 0,793 | 0,820 | +0,027 [−0,011; 0,067] | 0,815 | 1,6 / 1,2 % | 1,2 / 1,2 % | 1,5 / 1,2 % |
| 6 m | Muerte | 54 | 0,789 | 0,797 | +0,008 [−0,049; 0,066] | — | 1,2 / 1,1 % | 2,5 / 1,1 % | — |
| 6 m | Respiración antes o a la vez | 634 | 0,721 [0,699–0,742] | 0,760 [0,741–0,780] | **+0,039 [0,025; 0,053]** | 0,757 | 13,6 / 11,7 % | 12,7 / 11,7 % | 11,2 / 11,7 % |
| 12 m | Solo gastrostomía | 513 | 0,824 [0,803–0,843] | 0,825 [0,801–0,846] | +0,001 [−0,009; 0,011] | 0,820 | 12,6 / 12,4 % | 12,7 / 12,4 % | **8,0 / 12,4 %** |
| 12 m | Solo VNI | 989 | 0,705 [0,684–0,722] | 0,722 [0,702–0,741] | **+0,018 [0,005; 0,033]** | 0,719 | 24,7 / 24,1 % | 24,7 / 24,1 % | **14,9 / 24,1 %** |
| 12 m | Ambas | 134 | 0,704 | 0,742 | +0,038 [0,002; 0,078] | 0,724 | 3,3 / 3,4 % | 2,7 / 3,4 % | 2,5 / 3,4 % |
| 12 m | Muerte | 114 | 0,742 | 0,783 | +0,041 [0,003; 0,081] | — | 3,1 / 2,8 % | **6,9 / 2,8 %** | — |
| 12 m | Respiración antes o a la vez | 1.123 | 0,712 [0,691–0,732] | 0,731 [0,713–0,749] | **+0,019 [0,006; 0,032]** | 0,729 | 28,0 / 27,4 % | 27,4 / 27,4 % | **19,1 / 27,4 %** |

Thorin, en la misma población (de su `results/metricas.md`): AUC a 12 m de 0,822 en solo
gastrostomía, 0,705 en solo VNI y 0,711 en respiración antes o a la vez, con la misma
calibración que David.

**Cómo leerlo:**
- **Gastrostomía:** los tres modelos discriminan igual.
- **VNI:** zhip discrimina mejor de forma significativa, y su CIF sin calibrar está tan bien
  calibrada como la de David.
- **Muerte:** zhip sobreestima con las etiquetas de David porque se entrenó contando todas las
  muertes posteriores a la última visita. Su 6,9 % se parece a lo observado con una ventana de
  90 días (5,6 %).
- **Capa isotónica de zhip:** empeora mucho la calibración a 12 meses.

**Lo que no es comparable:**
- La tabla de 180 días del README de zhip usa sus propias etiquetas, AUC con casos completos e
  IPCW, y todos los estados.
- Los folds de zhip son distintos de los de David; las dos predicciones son fuera de fold, pero
  no de los mismos modelos.
- zhip entrena con 6.144 pacientes, incluidos los que ya tienen un evento, que van a los
  estados 1-3.

---

## 2. Fortalezas que conviene conservar

**David**
- Etiquetas y cohorte fieles a AGENT_CONTEXT, con validación frente a eventos adversos
  (84,5 % detectados, retraso mediano de 20 días) y diagrama TRIPOD.
- Modelo interpretable con OR clínicos e IC agrupados; buena calibración; reloj desde el inicio
  de síntomas, trasladable a consulta y a ASSESS.
- La batería de validación más completa: sensibilidad, subgrupos, Lizio, curva de decisión con
  Aalen-Johansen, ventana de muerte y voz.
- App que solo usa agregados, con un motor probado frente al modelo (< 1e-9), dos perfiles,
  avisos y validación de rangos.
- Cumplimiento: nada por paciente en git; condiciones de VOC-ALS documentadas.

**Thorin** (aportación propia, distinta de la copia del código de David)
- Lo copiado: `02_tabla_landmarks.py` y `04_sensibilidad_ventana_muerte.py` son idénticos salvo
  un comentario; la mayor parte de los dos `03_*` coincide.
- **Respaldo L2** cuando MNLogit falla (singularidad o separación), con escalado aprendido en
  train y conversión de vuelta a coeficientes en escala clínica. Útil como red de seguridad.
- **Lizio con Brier** y comparación AF-PM frente al modelo en exactamente las mismas filas.
- Redacción prudente de límites (AF-PM no equivale a validarlo; VNI con AUC moderado).

**zhip**
- **Estructura multiestado** (siguiente evento tras gastrostomía o VNI), que AGENT_CONTEXT
  marca como extra opcional.
- **Información adicional que mejora la VNI**: ítems por separado (R1, R2, Q10), total del
  ALSFRS-R, mínimos y pendientes a 90 y 180 días, fuerza de prensión, días desde la última
  medida, laboratorio y neurofilamentos. Es la explicación probable de las +0,02 a +0,04 de AUC.
- Métricas con IPCW y Brier, curva de decisión, calibración por subgrupos y baseline logístico.
- App rica en funciones: qué pasaría si, siguiente paso y contribuciones locales.

---

## 3. Problemas y riesgos, por gravedad

**zhip**
1. *Crítico:* datos por paciente en git y GitHub, y app que muestra pacientes reales (ver
   Cumplimiento).
2. *Alto:* muerte sin ventana tras la última visita; da por hecho que no hubo gastrostomía ni
   VNI en huecos largos (hasta 24 meses). Sesga la muerte al alza y el resto a la baja en
   pacientes que dejan de acudir.
3. *Medio:* la capa isotónica, ajustada por causa y horizonte, descalibra a 12 meses (VNI 14,9 %
   frente a 24,1 %) y rompe la suma de las CIF. Usar la CIF sin calibrar.
4. *Medio:* reloj desde la primera visita del ensayo (`days_since_first_visit`) y unas 85
   variables, algunas raras fuera de ensayos (neurofilamentos, laboratorio): peor
   trasladabilidad y explicabilidad.
5. *Bajo:* pendientes de dos puntos con ≥ 7 días (ruidosas); rutas absolutas; pickle.

**Thorin**
1. *Alto:* no es reproducible por sí solo (sin 01; ruta de datos inexistente; README
   inconsistente).
2. *Medio:* modelo final con L2, sin IC ni p. Sus notas indican matrices singulares en MNLogit.
   Con los mismos datos, la versión de David converge gracias a la regla de indicadores (≥ 1 %
   de ausentes y fusión de los casi idénticos). Conviene revisar por qué su ejecución no lo hizo.
3. *Bajo:* app mínima (ΔFS y pendientes a mano, sin avisos ni tests).

**David (crítica propia)**
1. *Alto:* **discrimina peor la VNI que zhip** (−0,04 a 6 meses). El modelo lineal con pocas
   variables deja información fuera: R1 y R2 por separado, total del ALSFRS-R, pendientes
   cortas, fuerza de prensión. El AUC de VNI (0,70–0,72) es el punto más débil.
2. *Medio:* la muerte está infraestimada por la ventana de 30 días (2,8 % frente a 5,6 % con
   90). Es una decisión del equipo, pero la app muestra esa cifra baja.
3. *Medio:* sin efectos no lineales (por ejemplo, capacidad vital o edad) ni interacciones
   (inicio bulbar × bulbar); sin modelo del evento siguiente.
4. *Medio:* solo validación interna; el modelo de voz es débil (0/9 con bulbar ≤ 6), aunque
   bien declarado.
5. *Bajo:* app no probada en navegador real ni en móvil; ALSFRS-R con redacción simplificada; el
   test depende de `data/processed`.
6. *Bajo:* el evento se fecha en la visita (retraso de unos 20 días); el mes de la censura se
   observa solo en parte.

---

## 4. Propuesta de modelo final

**Núcleo: el modelo landmark multinomial de David.** Es interpretable, está calibrado, sigue
AGENT_CONTEXT, tiene la app que cumple la normativa y la validación más completa. A ese núcleo
se le incorpora la información que hace a zhip mejor en VNI, sin renunciar a la
interpretabilidad. zhip se mantiene como **modelo de referencia ("challenger")** documentado,
para mostrar cuánto margen de discriminación queda.

| Orden | Paso | Origen | Estimación |
|---|---|---|---|
| 0 | **Cumplimiento**: cambiar la contraseña; `git rm --cached`; `.gitignore`; repo nuevo sin historial; app de zhip sin pacientes reales | — | 1 h (equipo) |
| 1 | **Ampliar predictores del landmark** con 4-6 variables de zhip, decididas antes de probar: R1 y R2 por separado (en vez de la subescala respiratoria), total del ALSFRS-R o subescala motora, pendiente de la respiratoria a 90 días, fuerza de prensión (con indicador) y días desde la última capacidad vital. Mismos folds; se queda lo que suba el AUC de VNI ≥ 0,01 sin empeorar la calibración. | zhip | 3 h |
| 2 | **No linealidad controlada**: splines restringidos (3 nudos) en capacidad vital, edad y ΔFS, y la interacción inicio bulbar × bulbar. Comparar con la versión lineal (log-loss y AUC); los OR se explican con gráficos de efecto. | — | 2 h |
| 3 | **Respaldo L2** cuando MNLogit no converja (código de Thorin), avisando de que entonces no hay IC. | Thorin | 0,5 h |
| 4 | **Modelos del evento siguiente** (estados 1 y 2 de zhip, pero como multinomial landmark): tras la gastrostomía → VNI o muerte; tras la VNI → gastrostomía o muerte. Pantalla de "qué viene después" en la app. | zhip | 4 h |
| 5 | **Métricas adicionales**: Brier con IPCW y Brier en Lizio, en `metricas.md`. | zhip, Thorin | 1,5 h |
| 6 | **App**: deslizadores de qué pasaría si (capacidad vital, peso, bulbar, respiratoria) sobre el motor probado; prueba en navegador y móvil; selector catalán/castellano (zhip ya tiene textos en catalán). | zhip | 3 h |
| 7 | **Documentar zhip como referencia**: tabla de arriba y una frase en la app ("un modelo de árboles con más variables discrimina algo mejor la VNI; se ha preferido el interpretable"). | zhip | 1 h |
| 8 | **Validación externa** en ASSESS ALL ALS cuando esté descargado (visitas cada 4 meses; capacidad vital ≈ SVC). | — | 4-6 h |

**Total: unas 20 h** (pasos 0-7: unas 16 h; validación externa aparte).

**Criterio para aceptar los cambios:**
- AUC de VNI y de respiración antes o a la vez a 6 y 12 meses ≥ +0,01, con IC pareado, sin
  bajar en gastrostomía.
- Error de calibración por deciles ≤ el actual.
- Mantener el test motor = modelo < 1e-9.
- Si el modelo ampliado no alcanza a zhip, se declara la diferencia (unos 0,02-0,04 de AUC de
  VNI) como el precio de la interpretabilidad.

**Qué no incorporar:**
- La capa isotónica de zhip (descalibra a 12 meses).
- Su definición de la muerte (contradice la decisión 7). Si el equipo quiere más muertes, que
  sea cambiando la decisión 7 de forma explícita, por ejemplo a 90 días, con la sensibilidad ya
  hecha.
- El reloj desde la primera visita del ensayo.
- Laboratorio y neurofilamentos en la app pública: suelen faltar en consulta y aumentan los
  avisos de dato ausente. Como mucho, en un análisis de sensibilidad.

# Validación externa federada · Federated external validation

**ES** · Paquete para validar el modelo final de ELA (gastrostomía, ventilación no invasiva y
muerte como riesgos competitivos) **en el centro que tiene los datos**, sin que los datos salgan de
allí. El script solo devuelve **métricas agregadas** y suprime cualquier cifra con menos de 20
personas, casos o controles.

**EN** · Package to validate the final ALS model (gastrostomy, non-invasive ventilation and death
as competing risks) **at the site that holds the data**, without the data leaving the site. The
script returns **aggregated metrics only** and suppresses any figure based on fewer than 20
people, cases or controls.

---

## 1. Uso · Usage

```bash
# Desde modelo_FINAL/validacion_externa/  ·  From modelo_FINAL/validacion_externa/
python crear_sintetico.py                                   # datos sintéticos de prueba / synthetic test data
python validar.py datos_sinteticos/sintetico.csv --salida ejemplo_salida
python validar.py SUS_DATOS.csv --salida resultados/        # sus datos / your data
#   --landmark primera|todas      (por defecto/default: primera = first visit)
#   --etiqueta alsfrs|dispositivos (por defecto/default: alsfrs = same rule as training)
```

- **Requisitos / requirements:** Python ≥ 3.10, numpy, pandas. `lifelines` es opcional pero
  recomendable: con él, la incidencia observada (Aalen-Johansen) se calcula igual que en la
  evaluación interna. / `lifelines` optional but recommended, so that the observed incidence
  matches the internal evaluation.
- El paquete usa / uses `../src/motor_web.py`, `../app/motor.py` y
  `../results/modelo_coeficientes.json`. Para enviarlo, copiar `modelo_FINAL/` sin `data/`. / To
  ship it, copy `modelo_FINAL/` without `data/`.
- **Salida / output:** `metricas_agregadas.json` y `.md`. AUC (IC 95 % bootstrap), calibración por
  deciles o quintiles de riesgo (≥ 20 por grupo), incidencia acumulada predicha frente a observada
  a 6 y 12 meses para solo gastrostomía, solo VNI, ambos, muerte y "respiración antes o a la vez".
  Nunca hay filas por paciente. / never per-patient rows.
- `ejemplo_salida/` muestra el resultado con los datos **sintéticos**, que no miden el rendimiento
  real. / shows the output on **synthetic** data (not a performance estimate).

### Recalibración del intercepto · Intercept recalibration

**ES**
- Por defecto, `validar.py` estima además **un desplazamiento por causa** (δ para solo
  gastrostomía, solo VNI, ambos y muerte). Se suma al intercepto (`coeficientes[k]["const"]`) para
  que la incidencia predicha media a **12 meses** sea igual a la observada (Aalen-Johansen) en los
  datos del centro.
- Las causas con menos de 20 casos no se recalibran (δ = 0).
- La salida (`recalibracion` en el JSON y una tabla en el `.md`) incluye δ y la calibración
  **antes** y **después**, de dos formas:
  - **en la muestra**: optimista, porque se estima y se evalúa con los mismos pacientes;
  - **con validación cruzada en dos mitades** de pacientes: δ se estima en una mitad y se evalúa en
    la otra.
- Solo se devuelven agregados: δ (4 números) y métricas, nunca datos individuales.
- Se desactiva con `--sin-recalibrar`.
- **Qué esperar** (validación interna-externa en PRO-ACT, 5 grupos de origen, validación cruzada):
  - la diferencia media entre predicho y observado a 12 meses baja de 9,5 a 0,4 puntos en VNI
    (peor grupo, de 14,3 a 0,8) y de 3,5 a 1,4 en gastrostomía;
  - el error por grupos de riesgo de VNI baja de 11,1 a 5,2 puntos, porque el intercepto corrige
    el nivel, no la pendiente;
  - el AUC apenas cambia (≤ 0,02).

  Detalle en `../results/validacion_interna_externa.md`.
- **Uso:** para aplicar el modelo recalibrado en el centro, sumar δ al `const` de cada categoría
  en una copia de `modelo_coeficientes.json`. Hay que documentarlo como versión recalibrada local.

**EN**
- By default `validar.py` also estimates **one shift per cause** (δ for gastrostomy only, NIV only,
  both and death). It is added to the intercept (`coeficientes[k]["const"]`) so that the mean
  predicted **12-month** incidence equals the observed one (Aalen-Johansen) at the site.
- Causes with fewer than 20 cases are not recalibrated (δ = 0).
- The output reports δ and calibration **before** and **after**, both **in-sample** (optimistic)
  and with **2-fold cross-validation** over patients.
- Aggregates only (four δ values and metrics).
- Disable it with `--sin-recalibrar`.
- **Expected effect** (PRO-ACT internal-external validation, cross-validated): NIV 12-month mean
  |predicted − observed| goes from 9.5 to 0.4 points (worst group, 14.3 to 0.8); the NIV error by
  risk group goes from 11.1 to 5.2 points; AUC changes by ≤ 0.02.

## 2. Formato del CSV · CSV format

Una fila por **registro** (visita o medición), formato largo. Los datos del paciente (`edad`,
`sexo`, `inicio`, `meses_inicio_primera`, desenlaces) se leen de su primera fila.
/ One row per **record** (visit or measurement), long format. Patient-level fields are read from
the patient's first row.

| Columna / column | Tipo / type | Obligatoria / required | Descripción (ES) | Description (EN) |
|---|---|---|---|---|
| `id` | texto | sí | Identificador **seudonimizado** del paciente | **Pseudonymised** patient id |
| `dia` | número | sí | Días desde la **primera visita ALSFRS-R** del paciente (= 0) | Days since the patient's **first ALSFRS-R visit** (= 0) |
| `edad` | número | sí | Edad (años) en la primera visita | Age (years) at first visit |
| `sexo` | `mujer`/`hombre` | sí | | female/male |
| `inicio` | `bulbar`/`no_bulbar`/`desconocido` | sí | Sitio de inicio (bulbar + espinal = `bulbar`) | Site of onset (bulbar + limb = `bulbar`) |
| `meses_inicio_primera` | número | no | Meses desde el inicio de síntomas hasta la primera visita | Months from symptom onset to first visit |
| `q1`…`q12`, `q5a`, `q5b` | 0–4 | sí (en visitas) | Ítems ALSFRS-R (q5a sin gastrostomía, q5b con gastrostomía) | ALSFRS-R items |
| `gastrostomia`, `vni` | 0/1 | no | Ya tiene gastrostomía / ya usa VNI en ese registro | Already has gastrostomy / uses NIV |
| `vc`, `vc_tipo` | %, `FVC`/`SVC` | no | Capacidad vital (% del previsto) y tipo | Vital capacity (% predicted) and type |
| `peso`, `peso_unidad` | número, `kg`/`lb` | no | Peso y unidad (indicar siempre la unidad) | Weight and unit (always give the unit) |
| `dia_muerte` | número | no | Día (desde la primera visita) de la muerte | Day of death |
| `dia_gastrostomia_dispositivo`, `dia_vni_dispositivo` | número | no | Inicio del dispositivo (para `--etiqueta dispositivos`) | Device start (for `--etiqueta dispositivos`) |

**Etiquetas / labels.**
- Con `--etiqueta alsfrs` (principal) se usan las mismas reglas que en el entrenamiento:
  gastrostomía si Q3 ≤ 1 o Q5b informado; VNI si R3 (q12) ≤ 3; muerte solo si ocurre como mucho
  30 días después de la última visita.
- Con `dispositivos` se usan las fechas de inicio de sonda y VNI.
- Se excluyen los pacientes con menos de 2 visitas o con evento en la primera visita.
- / Same rules as training; patients with < 2 visits or an event at the first visit are excluded.

## 3. Equivalencias con ASSESS ALL ALS · Mapping to ASSESS ALL ALS

Fuente / source: diccionario de datos público de ASSESS ALL ALS en Synapse,
**`DD_ALLALS_AS_2026_04_22.csv`** (versión del 22-04-2026). No se incluye en este repositorio. /
Not included in this repository.

| Nuestro campo / our field | Vista / view | Campo ASSESS | Codificación / coding |
|---|---|---|---|
| `id` | todas | `SubjectUID` | Seudonimizar / pseudonymise |
| fecha de la visita (→ `dia`) | `v_ALLALS_AS_ASSEALSFRSR` | `ftdat` | Fecha de calendario / calendar date |
| `q1` habla | ASSEALSFRSR | `speech_ftorres` | 0–4 |
| `q2` salivación | ASSEALSFRSR | `saliva_ftorres` | 0–4 |
| `q3` deglución | ASSEALSFRSR | `swallow_ftorres` | 0–4 |
| `q4` escritura | ASSEALSFRSR | `hndwrit_ftorres` | 0–4 |
| `q5a` cortar sin gastrostomía | ASSEALSFRSR | `utenwog_ftorres` | 0–4 |
| `q5b` cortar con gastrostomía | ASSEALSFRSR | `utenwg_ftorres` | 0–4 |
| `gastrostomia` | ASSEALSFRSR | `gastro_ftorres` | 1 = Yes → 1; 2 = No → 0 |
| `q6`…`q9` | ASSEALSFRSR | `hygiene_ftorres`, `bedcloth_ftorres`, `walking_ftorres`, `stairs_ftorres` | 0–4 |
| `q10` disnea (R-1) | ASSEALSFRSR | `dyspnea_ftorres` | 0–4 |
| `q11` ortopnea (R-2) | ASSEALSFRSR | `ortho_ftorres` | 0–4 |
| `q12` insuficiencia respiratoria (R-3) | ASSEALSFRSR | `respins_ftorres` | 0–4 |
| `vc` | `v_ALLALS_AS_ASSEVC` | `vcpp_reorres` | % del previsto (no usar los litros `svc_t*_reorres`) |
| `vc_tipo` | ASSEVC | `svctest` | 1 = SVC; 2 = FVC |
| fecha de la capacidad vital (→ `dia`) | ASSEVC | `redat` | Registro de medición propio / own measurement row |
| `peso` | `v_ALLALS_AS_ASSEVITSIGN` | `weight_vsorres` | |
| `peso_unidad` | ASSEVITSIGN | `weight_vsorresu` | 1 = Kilograms → `kg`; 2 = Pounds → `lb` |
| fecha del peso (→ `dia`) | ASSEVITSIGN | `vsdat` | Registro de medición propio |
| `dia_gastrostomia_dispositivo` | `v_ALLALS_AS_ASSEKEYDEV` | `ft` (1 = Yes) + `prstdat` (con `prtrt` = 1 feeding tube) | Fecha de inicio → días |
| `dia_vni_dispositivo` | ASSEKEYDEV | `niv` (1 = Yes) + `prstdat` (con `prtrt` = ventilation) | ⚠ El código de `prtrt` para ventilation aparece vacío en el diccionario: **confirmar con IDIBELL** / confirm with IDIBELL |
| `meses_inicio_primera` | `v_ALLALS_AS_ASSEALSHIST` | `mhstdat` | (primera `ftdat` − `mhstdat`) en días / 30.44 |
| `inicio` | ASSEALSHIST | `bulb_mhloc`, `limb_mhloc` | bulbar marcado → `bulbar`; solo limb → `no_bulbar`; ninguno → `desconocido` |
| `dia_muerte` | `v_ALLALS_AS_ASSEPARTFINDI` | `dsdecod` = 5 (Participant Died) + `dsstdat` | Fecha → días |
| `sexo` | `v_ALLALS_AS_ASSEDEMOG` | `sex` | 1 = Female → `mujer`; 2 = Male → `hombre`; 3/90/95 → vacío |
| `edad` | ASSEDEMOG | `brthdat` | (primera `ftdat` − `brthdat`) / 365.25 |
| cohorte | `v_ALLALS_AS_ASSEICF` | `dsicf` | Incluir 1–2 (sintomáticos presencial/remoto); **excluir 3 (controles)** |

### Conversión de fechas · Date conversion

**ES**
1. Para cada `SubjectUID`, la **primera visita** es la `ftdat` más antigua con ALSFRS-R; ese día
   es el **día 0**.
2. Toda fecha del paciente (`ftdat`, `redat`, `vsdat`, `prstdat`, `dsstdat`) se convierte a
   `dia = (fecha − primera ftdat)` en días enteros. Si es anterior a la primera visita, el número
   sale negativo; se puede dejar así, porque solo cuenta lo que ocurre hasta cada visita.
3. Las mediciones de capacidad vital y peso van en **filas propias**, cada una con su `dia`; el
   motor elige la última dentro de la ventana (90 días para la capacidad vital, 60 para el peso).
4. `meses_inicio_primera = (primera ftdat − mhstdat) / 30.44`. Si sale negativo o mayor de 120,
   el motor lo trata como no plausible.
5. Las fechas no salen del centro: solo se usan para calcular `dia`, y el CSV de entrada se queda
   en el centro.

**EN**
1. For each `SubjectUID`, the **first visit** is the earliest ALSFRS-R `ftdat`; that day is
   **day 0**.
2. Every patient date (`ftdat`, `redat`, `vsdat`, `prstdat`, `dsstdat`) becomes
   `dia = (date − first ftdat)` in whole days (negative if before the first visit).
3. Vital capacity and weight measurements go in **their own rows**, each with its own `dia`; the
   engine picks the latest one within the window (90 days for vital capacity, 60 for weight).
4. `meses_inicio_primera = (first ftdat − mhstdat) / 30.44`; negative or > 120 months is treated
   as implausible by the engine.
5. Dates never leave the site; only `dia` is computed, and the input CSV stays local.

### Diferencias esperables con PRO-ACT · Expected differences from PRO-ACT

**ES**
- ASSESS tiene visitas cada ~4 meses, más espaciadas que las de PRO-ACT (~1 mes). Habrá más
  capacidades vitales y pesos fuera de ventana (→ indicadores de ausente) y más eventos que caigan
  juntos en "ambos".
- La capacidad vital es casi siempre SVC.
- La población procede de práctica clínica, no de ensayos clínicos.
- La validación interna-externa en PRO-ACT (`results/validacion_interna_externa.md`) muestra que
  el **orden** de riesgo se mantiene entre orígenes, pero la **calibración** puede desviarse hasta
  ±15 puntos en la VNI. Conviene informar también de la recalibración del intercepto.

**EN**
- ASSESS visits are every ~4 months (PRO-ACT ~monthly): more vital capacity and weight values out
  of window, and more events landing together in "both".
- Vital capacity is mostly SVC.
- The population comes from clinical practice, not clinical trials.
- The internal-external validation shows **ranking** transfers across sources, while
  **calibration** may shift by up to ±15 points for NIV; reporting an intercept recalibration is
  advisable.

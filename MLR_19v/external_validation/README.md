# Federated external validation of the regression model

A participating centre can score its own cohort locally. The script returns aggregate metrics and suppresses figures based on fewer than 20 people, cases or controls. The supplied example is synthetic.

## Run locally

Use Python 3.10 or later with NumPy and pandas. Install lifelines to match the internal Aalen–Johansen incidence estimator. For a participating site, distribute the MLR_19v directory without its data directory. The package uses the relative paths `../src/motor_web.py`, `../app/motor.py` and `../results/modelo_coeficientes.json`.

From this directory:

```bash
python crear_sintetico.py
python validar.py datos_sinteticos/sintetico.csv --salida ejemplo_salida
python validar.py /path/to/local.csv --salida local_results
```

Choose the first eligible visit (default) or all eligible visits with `--landmark primera|todas`. Choose the training label definition (default) or device dates with `--etiqueta alsfrs|dispositivos`. The output files `metricas_agregadas.json` and `metricas_agregadas.md` contain AUC with bootstrap 95% confidence intervals, calibration by risk decile or quintile (at least 20 per group), and predicted versus observed incidence at 6 and 12 months for each competing event and the ventilation-before-or-alongside-gastrostomy summary.

## Intercept recalibration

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

The gastrostomy mean discrepancy fell from 3.5 to 1.4 percentage points. The worst NIV group went from 14.3 to 0.8 points. See the [internal-external analysis](../results/validacion_interna_externa.md). To apply a fitted shift locally, add each cause-specific shift to its intercept in a separate copy of the coefficients and record that version as locally recalibrated.

## Input CSV

Use one row per visit or measurement. Enter patient-level fields and event dates on the first row for each patient. Preserve the field names and categorical codes below.

| Field | Values and units |
|---|---|
| `id`, `dia` | Required pseudonymised ID and days since the first ALSFRS-R visit |
| `edad`, `sexo`, `inicio` | Required age in years at first visit, sex (`mujer` or `hombre`) and onset site (`bulbar`, `no_bulbar` or `desconocido`). Code combined bulbar and limb onset as bulbar. |
| `meses_inicio_primera` | Optional months from symptom onset to the first visit |
| `q1`–`q12`, `q5a`, `q5b` | ALSFRS-R item scores (0–4) on visit rows. Use the applicable cutting-food item according to gastrostomy status. |
| `gastrostomia`, `vni` | Optional 0/1 flags for current gastrostomy or NIV |
| `vc`, `vc_tipo` | Optional vital capacity (% predicted) and measurement type (`FVC` or `SVC`) |
| `peso`, `peso_unidad` | Optional weight with explicit unit (`kg` or `lb`) |
| `dia_muerte` | Optional day of death relative to first visit |
| `dia_gastrostomia_dispositivo`, `dia_vni_dispositivo` | Recorded start days for device-based labels |

The primary ALSFRS-R rules flag gastrostomy at Q3 ≤ 1 or a recorded Q5b, and ventilation at Q12 ≤ 3. Death counts up to 30 days after the last visit. Device-based labels use the recorded start dates. The evaluation excludes people with fewer than two visits or an event at baseline.

## Mapping to ASSESS ALL ALS

Source: the public Synapse data dictionary `DD_ALLALS_AS_2026_04_22.csv` (22 April 2026). Some view names below omit the common `v_ALLALS_AS_` prefix.

| View | Source fields | Local fields and coding |
|---|---|---|
| All | `SubjectUID` | Pseudonymise as `id` |
| ASSEALSFRSR | `ftdat` | Visit date for `dia` |
| ASSEALSFRSR | `speech_ftorres`, `saliva_ftorres`, `swallow_ftorres`, `hndwrit_ftorres` | Q1–Q4 in order, scored 0–4 |
| ASSEALSFRSR | `utenwog_ftorres`, `utenwg_ftorres`, `gastro_ftorres` | Q5a without gastrostomy, Q5b with gastrostomy. For gastrostomy status, 1 means yes and 2 means no. |
| ASSEALSFRSR | `hygiene_ftorres`, `bedcloth_ftorres`, `walking_ftorres`, `stairs_ftorres` | Q6–Q9 in order |
| ASSEALSFRSR | `dyspnea_ftorres`, `orthopnea_ftorres`, `respins_ftorres` | Q10–Q12 in order |
| ASSEVC | `vcpp_reorres`, `svctest`, `redat` | Vital capacity as % predicted (the svc_t* fields are litres), type (1 SVC, 2 FVC) and measurement date |
| ASSEVITSIGN | `weight_vsorres`, `weight_vsorresu`, `vsdat` | Weight, unit (1 kg, 2 lb) and measurement date |
| ASSEKEYDEV | `ft`, `niv`, `prtrt`, `prstdat` | Device start date when the corresponding flag is 1. Feeding tube has treatment code 1. The dictionary leaves the ventilation treatment code blank. Confirm this mapping with IDIBELL. |
| ASSEALSHIST | `mhstdat`, `bulb_mhloc`, `limb_mhloc` | Symptom onset date and site. Bulbar checked maps to `bulbar`, limb only to `no_bulbar`, neither to `desconocido`. |
| ASSEPARTFINDI | `dsdecod`, `dsstdat` | Use disposition 5 and its date for day of death |
| ASSEDEMOG | `sex`, `brthdat` | Sex 1 female, 2 male, 3/90/95 missing. Age is days between birth and the first visit divided by 365.25. |
| ASSEICF | `dsicf` | Include groups 1–2 (symptomatic, in person or remote). Exclude group 3 (controls). |

### Date conversion

1. For each `SubjectUID`, the **first visit** is the earliest ALSFRS-R `ftdat`; that day is
   **day 0**.
2. Every patient date (`ftdat`, `redat`, `vsdat`, `prstdat`, `dsstdat`) becomes
   `dia = (date − first ftdat)` in whole days (negative if before the first visit).
3. Vital capacity and weight measurements go in **their own rows**, each with its own `dia`; the
   engine picks the latest one within the window (90 days for vital capacity, 60 for weight).
4. `meses_inicio_primera = (first ftdat − mhstdat) / 30.44`; negative or > 120 months is treated
   as implausible by the engine.
5. Dates never leave the site; only `dia` is computed, and the input CSV stays local.

### Expected differences from PRO-ACT

- ASSESS visits are every ~4 months (PRO-ACT ~monthly): more vital capacity and weight values out
  of window, and more events landing together in "both".
- Vital capacity is mostly SVC.
- The population comes from clinical practice, not clinical trials.
- The internal-external validation shows **ranking** transfers across sources, while
  **calibration** may shift by up to ±15 points for NIV; reporting an intercept recalibration is
  advisable.

# bitsxLaMarató 2026 · Respiratory and nutritional support in ALS

**Challenge 1 · Amyotrophic lateral sclerosis (ALS) · IDIBELL**

At an ALS follow-up visit, what is the probability that **ventilation will be recorded before or at the same visit as gastrostomy** in the next 3, 6 or 12 months?

We started with multinomial logistic regression, compared four modelling approaches and chose a seven-variable XGBoost model for a web portal. Clinicians, patients and families can explore how the estimates change as new visits become available.

**Key finding.** At six months, the frozen XGBoost model ranked gastrostomy-first cases more reliably than ventilation-first cases (ROC AUC **0.824** and **0.752**, respectively, across 1,400 evaluable first visits). Identifying the exact first event was harder. The highest-probability rule achieved a five-class macro F1 of **0.239**.

[Try the portal](#try-the-portal) · [Prediction target](#what-the-model-predicts) · [Models](#from-regression-to-xgboost) · [Results](#internal-evaluation) · [Figure guide](#guide-to-the-figures) · [Reproduction](#reproduce-the-analysis)

> **Research prototype.** All evaluation is internal to PRO-ACT clinical trials. The estimates reflect recorded treatment patterns and the way visits were documented. They cannot establish clinical need or the right time to start treatment. Do not use the portal for clinical decisions.

The [challenge bibliography](Bibliography/) contains the background presentations. The [model comparison package](PROACT_models/README.md) provides the reproduction scripts for the four candidates.

## Try the portal

For the offline demo, [download EstELA.html](https://github.com/ThorinOakenShield97/bitsxLaMarato2026-BioManiacs-EstELA/raw/refs/heads/main/EstELA.html) and open the saved file in your browser. The file includes the interface, trained model and six fictional cases.

The [React and TypeScript portal](Web_Portal/README.md) includes the fitted model and six fictional cases. You can run the demo without Python or access to PRO-ACT. Use a recent Node.js 22 release (22.22.2 or later in the 22.x series) and npm. From the repository root, run

```bash
cd Web_Portal
npm ci
npm run dev
```

Open the local URL printed by Vite. The interface is available in Spanish and Catalan. To preview a production build, run `npm run build` followed by `npm run preview` in the same directory.

### A short walkthrough

1. **Start with a fictional case.** Open **Probar con casos ficticios** and choose **Marta**, aged 67, with bulbar onset and three visits. For manual entry, **Preparar visita** accepts a single visit. Add earlier visits if available.
2. **Read the estimate together.** In **Verlo juntos**, switch between 3, 6 and 12 months. The 100 figures represent a rounded distribution for people with similar profiles. The optional simplified questionnaire is an unvalidated conversation aid.
3. **Inspect the numbers.** In **Detalle profesional**, review missing inputs, monthly cumulative probabilities and the table for each horizon. Download the HTML report with charts or use the print dialog to save a PDF. Charts in the report can also be saved as SVG.
4. **Compare visits and profiles.** Use the sidebar to inspect data quality, follow Marta over time and compare her with **Jordi**, whose vital capacity declines while bulbar function is relatively preserved. Try **Carmen** for missing measurements and **Pere** to see why a prior ventilation record stops first-event prediction.

The browser checks the bundled model's SHA-256 fingerprint and computes predictions locally. Use the [synthetic profiles](Web_Portal/model/demo/pacientes_demo.json) for demonstrations. Keep identifiers out of forms and handle downloaded reports as sensitive files.

<details>
<summary>What happens when a hospital loads a JSON file?</summary>

**Datos de entrenamiento → Cargar datos o perfil JSON** offers experimental local recalibration. A centre can provide one eligible visit per person with follow-up time and a recorded outcome or censoring. The portal estimates up to four monthly intercept adjustments while keeping the XGBoost trees and preprocessing fixed. Reloading restores the PRO-ACT model.

The published metrics apply only to the base model. A local adjustment needs evaluation on separate patients. The [model specification](Web_Portal/docs/MODEL_SPEC.md) documents the JSON schema, synthetic example, sample requirements and safeguards.

</details>

## What the model predicts

**Time zero is the selected eligible visit.** We call this a *landmark*. The model uses information available through that visit and holds those measurements fixed for one forecast. A later eligible visit starts a new forecast with updated measurements.

The [PRO-ACT cohort code](XGBoost_7v/data.py) uses the Revised ALS Functional Rating Scale (ALSFRS-R) and death records to define five mutually exclusive states at each horizon. The scale items serve as proxies because the exact treatment dates between visits are unknown.

| State | Definition used for the XGBoost analysis |
| --- | --- |
| Event-free | Alive without either treatment signal through the horizon |
| Gastrostomy first | Swallowing score Q3 ≤ 1 or a recorded Q5b value before a ventilation signal |
| Ventilation first | Respiratory insufficiency score R3 (Q12) ≤ 3 before a gastrostomy signal. This definition can include invasive ventilation |
| Both together | Both signals first appear at the same visit. Their order between visits is unknown |
| Death first | Confirmed death before either signal, recorded within 30.44 days of the last assessment |

The five probabilities sum to 100% before rounding. **Ventilation before or together with gastrostomy** is the sum of *ventilation first* and *both together*. For example, 12% and 3% give a combined estimate of 15%. Counting it as a sixth outcome would double-count those people.

Death competes with the two treatment signals. If follow-up ends early without an observed event, the outcome at the horizon is **unknown**. Training uses completed event-free months and the interval containing an event. A partially observed final month lost to censoring contributes no full event-free interval.

## From regression to XGBoost

### 1. Multinomial logistic regression

[MLR_19v](MLR_19v/README.md) established the discrete-time competing-risks approach. Each eligible visit contributes monthly observations up to the first event, censoring or 12 months. The regression estimates the odds of each first event relative to remaining event-free that month.

The [landmark implementation](MLR_19v/src/03_modelo_landmark.py) uses demographics, symptom history, bulbar and respiratory scores, vital capacity, weight change and progression measures such as the rate of change in vital capacity. It includes linear and quadratic time terms, learns imputation values on training patients and falls back to L2-regularised regression if the unpenalised fit fails to converge. Its coefficients make the direction of each association inspectable.

### 2. Seven-variable XGBoost

[XGBoost_7v](XGBoost_7v/README.md) uses boosted decision trees to capture nonlinear relationships and interactions. The reduced model achieved similar discrimination to the other candidates with the fewest clinical inputs. This balance motivated its use in the portal.

![Reduced models compared by clinical input count and macro AUC. XGBoost uses seven inputs and reaches 0.823.](RESULTS_FIGURES/por_que_XGBoost.png)

In this development comparison, macro AUC ranged from 0.819 to 0.826. XGBoost used 7 inputs, Cox 9, the multistate model 10 and logistic regression 11. The small differences do not establish superiority.

| JSON field | Clinical input | Calculation at the selected visit |
| --- | --- | --- |
| `edad` | Baseline age | Years |
| `meses_inicio` | Time since symptom onset | Elapsed days divided by 30.44 |
| `bulbar` | Bulbar function | Q1 + Q2 + Q3, range 0–12 |
| `respiratoria` | Respiratory function | Q10 + Q11, range 0–8. Q12 defines the ventilation signal |
| `motora` | Motor function | Q4 + Q6 + Q7 + Q8 + Q9, range 0–20 |
| `vc` | Vital capacity | Most recent forced vital capacity (FVC) within 90 days, falling back to slow vital capacity (SVC) in that window. Enter 70 for 70% predicted |
| `cambio_peso` | Weight change | 100 × (recent weight / first valid weight − 1). Use a weight within 60 days. A 6% loss is −6 |

The portal may ask for more than seven fields because it uses questionnaire items, dates and treatment history to derive the inputs and check eligibility. The fitted pipeline adds seven missingness indicators and two time terms internally. Missing inputs use training medians. See the [example JSON](XGBoost_7v/example.json) and [training code](XGBoost_7v/train.py).

<details>
<summary>How monthly probabilities become a forecast</summary>

For month <em>m</em>, let <em>p₀(m)</em> be the conditional probability of remaining event-free and <em>pₖ(m)</em> the conditional probability of first event <em>k</em>. Start with event-free survival <em>S(0) = 1</em> and cumulative incidence <em>Fₖ(0) = 0</em>.

```text
Fₖ(m) = Fₖ(m − 1) + S(m − 1) × pₖ(m)
 S(m) =  S(m − 1) × p₀(m)
```

Only people still event-free at the start of the month can experience a first event that month. The [prediction engine](XGBoost_7v/predict.py) repeats this calculation through month 12.

</details>

## Internal evaluation

The two pipelines used **different patient splits and scoring rules**. Use the four-model comparison figures for a side-by-side comparison. Use the tables below to assess each implementation under its own protocol.

| Metric | Question it answers |
| --- | --- |
| ROC AUC | How often does a case receive a higher risk score than a control? Higher is better. |
| Calibration | When the model estimates a 10% risk for a group, does the event occur in about 10% of that group? |
| Brier score | How far are the probabilities from the observed outcomes, on average, in squared error? Lower is better. |
| F1 | How well does a classification rule balance precision and recall? A macro average gives each included class equal weight. |

### Multinomial regression · First eligible visit

[Evaluation protocol](MLR_19v/docs/holdout_2_3.md) · [Full results and confusion matrices](MLR_19v/results/holdout_2_3_auc.md)

Of 5,152 people, 3,434 were assigned to training and 1,718 to testing by patient ID (seed 42). The ROC analysis excludes people censored before each horizon and counts competing events as controls for the outcome of interest. Intervals use 1,000 patient bootstrap samples.

| Horizon | Evaluable people | Gastrostomy first AUC | Ventilation first AUC | Ventilation before or together AUC (95% CI) | Combined risk, predicted / observed |
| --- | ---: | ---: | ---: | ---: | ---: |
| 6 months | 1,455 | 0.846 | 0.701 | 0.705 (0.664–0.743) | 14.0% / 10.8% |
| 12 months | 1,079 | 0.843 | 0.709 | 0.713 (0.680–0.745) | 28.9% / 25.6% |

The regression ranked gastrostomy cases more reliably than ventilation cases. It overestimated the combined respiratory outcome by 3.2 percentage points at six months. Observed incidence uses the Aalen–Johansen estimator to account for competing events and censoring. The report also includes cause-specific Brier scores and macro F1 averaged over the **four events**.

### Seven-variable XGBoost · Six months

The patient split (seed 2026) allocated **2,404** people to fitting, **1,031** to model selection and **1,717** to a further internal evaluation.

- **Development.** The [portal summary](Web_Portal/model/resultados/resumen_xgboost.json) reports macro AUC **0.823** and multiclass Brier **0.343** across 4,844 evaluable visits from 836 people. Reusing the selection set to choose variables and thresholds can make performance look optimistic.
- **Frozen model.** The [internal evaluation](XGBoost_7v/internal_holdout/README.md) applied the fitted model and fixed thresholds to the other 1,717 people. This group had already been examined in earlier model comparisons. At six months, 317 people lacked an observable first-visit outcome.

| Metric | First visit | All eligible visits |
| --- | ---: | ---: |
| Evaluable people | 1,400 | 1,400 |
| Evaluable visits | 1,400 | 8,080 |
| Macro ROC AUC (95% CI) | 0.767 (0.733–0.800) | 0.802 (0.783–0.820) |
| Gastrostomy first AUC | 0.824 | 0.855 |
| Ventilation first AUC | 0.752 | 0.752 |
| Multiclass Brier score ↓ | 0.306 | 0.348 |
| Five-class macro F1, highest probability | 0.239 | 0.284 |
| Five-class macro F1, experimental thresholds | 0.326 | 0.364 |

Each visit counts once in the last column, giving more weight to people with longer follow-up. The difference between columns cannot isolate the benefit of updating predictions. Scores use inverse probability of censoring weighting (IPCW). Confidence intervals use 2,000 bootstrap samples drawn by patient.

**Calibration.** Across eligible visits, mean predicted versus observed frequencies were 7.93% versus 7.09% for gastrostomy first and 14.43% versus 13.95% for ventilation first. Agreement in the average can hide errors within risk groups.

**Classification.** At the first visit, experimental thresholds raised the number of people correctly assigned their event type from 26 to 104, while false alerts rose from 21 to 142. These are unweighted counts. The portal emphasises probabilities because a single label hides that trade-off.

[All horizons](XGBoost_7v/internal_holdout/metricas.csv) · [Confidence intervals](XGBoost_7v/internal_holdout/ic_6m.csv) · [Class frequencies](XGBoost_7v/internal_holdout/clases_6m.csv) · [Decision rules](XGBoost_7v/internal_holdout/reglas_6m.csv) · [Confusion matrices](XGBoost_7v/internal_holdout/matrices_6m.csv)

## Guide to the figures

The [19 figures](RESULTS_FIGURES/) use Spanish labels and decimal commas. **M1** denotes multinomial logistic regression, **M2** cause-specific Cox regression, **M3** XGBoost and **M4** a multistate model. These labels identify model families. The comparison panels include earlier versions, so use the frozen-model table above when reporting portal performance.

### Can the models rank risk and identify the first event?

| Chart | 3 months | 6 months | 12 months |
| --- | --- | --- | --- |
| ROC curves | [ROC 3](RESULTS_FIGURES/1.ROC_AUC_&_F1/roc_3m.png) | [ROC 6](RESULTS_FIGURES/1.ROC_AUC_&_F1/roc_6m.png) | [ROC 12](RESULTS_FIGURES/1.ROC_AUC_&_F1/roc_12m.png) |
| F1 heatmaps | [F1 3](RESULTS_FIGURES/1.ROC_AUC_&_F1/f1_3m.png) | [F1 6](RESULTS_FIGURES/1.ROC_AUC_&_F1/f1_6m.png) | [F1 12](RESULTS_FIGURES/1.ROC_AUC_&_F1/f1_12m.png) |

**ROC curves** plot sensitivity against the false-positive rate as the threshold varies. Each colour compares one class with all others. Curves closer to the top left indicate better ranking. The diagonal represents chance. At six months, the four models' macro AUCs ranged from 0.773 to 0.781 across 1,400 first visits with known outcomes.

![Six-month F1 by model and outcome. All four models score highly for event-free survival and zero for joint detection and death.](RESULTS_FIGURES/1.ROC_AUC_&_F1/f1_6m.png)

**F1 heatmaps** show the balance between precision and recall under a specific classification rule. Read across a row to compare outcomes. The last column gives each class equal weight. In the six-month M3 panel, ventilation first had AUC 0.771 but F1 0.110. A model can rank cases above controls while still assigning most people to the common event-free class.

### What changes when we apply thresholds?

[Logistic regression](RESULTS_FIGURES/2.thresholds/M1.png) · [Cox](RESULTS_FIGURES/2.thresholds/M2.png) · [XGBoost](RESULTS_FIGURES/2.thresholds/M3.png) · [Multistate](RESULTS_FIGURES/2.thresholds/M4.png)

Each chart compares the original 14-variable model with its reduced version. Grey bars show baseline macro F1 and green bars show F1 after applying class-specific thresholds. In the reduced M3 experiment, F1 rose from **0.282 to 0.376**. Thresholds change the assigned label while leaving the underlying probabilities unchanged. These exploratory cutoffs have no established clinical meaning.

### Which measurements are worth collecting?

| Figure | How to read it |
| --- | --- |
| [Predictor availability](RESULTS_FIGURES/3.predictor_comparison/disponibilidad.png) | Green shows the share of pre-event training visits with a measurement. Vital capacity was missing in 29.5% and weight change in 35.1%. This explains why the portal supports incomplete visits. |
| [Spearman correlations](RESULTS_FIGURES/3.predictor_comparison/correlacion.png) | Red indicates positive association, blue negative association and blank cells an unreliable estimate. Motor and total decline overlap strongly. Correlation alone cannot establish that a predictor is redundant. |
| [Incremental Brier score](RESULTS_FIGURES/3.predictor_comparison/incremental.png) | Rows are predictors and columns are models. The Brier score measures squared probability error. Negative changes indicate improvement. Bulbar function shows the largest reduction across all four columns. |
| Removal analysis · [M1](RESULTS_FIGURES/3.predictor_comparison/M1_retirada.png) · [M2](RESULTS_FIGURES/3.predictor_comparison/M2_retirada.png) · [M3](RESULTS_FIGURES/3.predictor_comparison/M3_retirada.png) · [M4](RESULTS_FIGURES/3.predictor_comparison/M4_retirada.png) | The sign reverses here. A positive bar means that removing the variable worsened the six-month Brier score. M3 lost most when bulbar function or vital capacity was removed. These are predictive contributions within a particular model. |

The [model selection graphic](RESULTS_FIGURES/por_que_XGBoost.png) summarises the trade-off between input count and discrimination. The [literature comparison](RESULTS_FIGURES/referencias.png) places the project alongside Lizio, Weinreich and Ackrivo. Compare the endpoints, follow-up periods and update schedules before reading the AUC row. The studies used different populations and prediction targets, which rules out a direct ranking.

## Reproduce the analysis

### Run the packaged predictor

The Python project was tested on Linux with Python 3.14 and CPU XGBoost. From the repository root, run

```bash
cd XGBoost_7v
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python predict.py example.json
```

This uses a fictional visit and the bundled model. The [Python project](XGBoost_7v/README.md) also contains an earlier Streamlit demo. The main portal lives in [Web_Portal](Web_Portal/).

### Rebuild with authorised PRO-ACT data

Keep raw data, individual records and intermediate files outside version control. The XGBoost pipeline expects the `2026_07_28_PROACT_ALL_FORMS` release with seven `F_PROACT_*.csv` files covering ALSFRS, DEATHDATA, DEMOGRAPHICS, ALSHISTORY, FVC, SVC and VITALSIGNS.

From `XGBoost_7v/`, set the path to your local data directory. The evaluation script scores the frozen model. The training script fits a separate copy under `retrained/`.

```bash
export PROACT_DATA_DIR="/path/to/2026_07_28_PROACT_ALL_FORMS"
python evaluar_holdout.py "$PROACT_DATA_DIR"
python train.py "$PROACT_DATA_DIR"
```

For the regression analysis, start at the repository root with the [MLR_19v dependencies](MLR_19v/README.md) installed and `PROACT_DATA_DIR` set.

```bash
python MLR_19v/src/01_preparar_datos.py
python MLR_19v/src/02_tabla_landmarks.py
python MLR_19v/src/13_holdout_2_3.py
```

## What remains to be validated

PRO-ACT represents trial participants. The XGBoost cohort also required follow-up, respiratory scale data and no treatment signal at the first assessment. Patients seen in routine care may differ in disease stage, visit frequency, missing measurements and access to treatment.

The next test is to freeze the model and evaluate it in an independent longitudinal cohort with compatible event definitions, dates and last follow-up. Check discrimination, calibration and classification by horizon **before** any local recalibration. The [VOC-ALS compatibility review](MLR_19v/docs/compatibilidad_proact_vocals.md) found a single assessment without the dated outcomes needed for this test.

## Licence

The repository uses the [MIT licence](LICENSE). Access to PRO-ACT and other datasets remains subject to their respective terms.

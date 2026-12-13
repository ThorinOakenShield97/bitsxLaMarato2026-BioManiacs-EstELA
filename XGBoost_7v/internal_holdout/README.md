# Internal evaluation of the seven-input XGBoost model

The frozen model was fitted on 2,404 patients, selected using 1,031 and evaluated on a further 1,717 PRO-ACT patients. The team had previously examined this test group during model comparisons. These results describe exploratory internal performance.

From the [model directory](../README.md), run `python evaluar_holdout.py /path/to/2026_07_28_PROACT_ALL_FORMS`. The script checks the split fingerprint and applies the thresholds stored in `artifacts/config.json`.

| At six months | First visit | All at-risk visits |
|---|---:|---:|
| Evaluable patients | 1,400 | 1,400 |
| Evaluable visits | 1,400 | 8,080 |
| Macro AUC | 0.767 | 0.802 |
| Gastrostomy-first AUC | 0.824 | 0.855 |
| Ventilation-first AUC | 0.752 | 0.752 |
| Multiclass Brier score | 0.306 | 0.348 |
| Macro F1 with experimental thresholds | 0.326 | 0.364 |

The all-visits analysis counts each eligible visit once, giving more weight to patients with more follow-up. The two columns describe different visit populations. At six months, 317 patients had an unobservable first-visit outcome and were excluded from the evaluable count.

Metrics use marginal inverse probability of censoring weights. AUC compares each class against the rest. The 95% confidence intervals use 2,000 patient-level bootstrap samples with weights recalculated and predictions fixed. The rule summaries and confusion matrices report unweighted counts. Event alerts include alerts that identified the wrong event type. Thresholds were selected on the first validation visit and then fixed.

| File | Contents |
|---|---|
| [metricas.csv](metricas.csv) | AUC, Brier score and highest-probability F1 at 3, 6 and 12 months |
| [ic_6m.csv](ic_6m.csv) | Six-month confidence intervals |
| [clases_6m.csv](clases_6m.csv) | Mean predicted risk, observed frequency and average precision by class |
| [reglas_6m.csv](reglas_6m.csv) and [matrices_6m.csv](matrices_6m.csv) | Decision rules and confusion matrices with and without thresholds |

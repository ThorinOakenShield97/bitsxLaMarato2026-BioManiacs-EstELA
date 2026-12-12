# Gastrostomia i insuficiència respiratòria en l'ELA

Dynamic, patient-level prediction of **when gastrostomy (PEG) is needed** and
**whether non-invasive ventilation (NIV / respiratory failure) comes first** in
amyotrophic lateral sclerosis (ALS), using the PRO-ACT data release.

Built for **bitsxLaMarató 2026 · Repte 1**.

![State distribution](artifacts/figures/fig_state_distribution.png)

## What is inside

- Leak-free feature engineering from ALSFRS-R, visit history, FVC/SVC, vitals,
  nutrition, NfL, routine labs and static history.
- A **multistate discrete-time survival model**: states 0 (no PEG/no NIV),
  1 (PEG only), 2 (NIV only), 3 (PEG + NIV). For each state a LightGBM
  multiclass model predicts the next monthly event. Cause-specific CIFs are
  obtained from the monthly hazards.
- Patient-level 5-fold **GroupKFold** validation, complete-case and IPCW metrics,
  calibration tables, decision-curve analysis, subgroup calibration and a
  cross-fitted **isotonic calibration layer**.
- A clinician-facing **Streamlit dashboard** with dynamic visit-level risks,
  24-month curves, what-if scenarios, conditional next-step predictions,
  feature contributions and an equity/validation tab.
- Reproducible artifacts: OOF predictions, calibration tables, models,
  metrics, figures and a Catalan report (`REPORT.md`).

## Quickstart

```bash
python -m pip install -r requirements.txt

# 1. Build the cohort / features / person-period tables
PROACT_DIR=/path/to/2026_07_28_PROACT_ALL_FORMS PYTHONPATH=src \
  python3 src/build_dataset.py

# 2. Train, validate and calibrate all four state models
PYTHONPATH=src python3 src/train.py --states 0,1,2,3 \
  --rounds 100 --rounds0 100 --splits 5

# 3. Regenerate figures and the cohort summary
LD_LIBRARY_PATH=/home/zhipeng/anaconda3/lib PYTHONPATH=src \
  python3 src/make_report_assets.py

# 4. Launch the dashboard
streamlit run app.py
```

If the PRO-ACT folder is in one of the default locations, `PROACT_DIR` is not
needed. The full pipeline takes about one minute on a laptop for the current
tables; the dashboard loads pre-trained boosters and needs no GPU.

## Project layout

```
src/config.py             paths, feature contract, LightGBM parameters
src/data.py               PRO-ACT loaders and event derivation
src/features.py           visit features, landmarks, monthly expansion
src/build_dataset.py      end-to-end dataset builder
src/cif.py                grid + cumulative incidence functions
src/metrics_utils.py      IPCW metrics, calibration, DCA, subgroups
src/train.py              5-fold GroupKFold training + isotonic calibration
src/predict.py            inference, curves and local contributions
src/make_report_assets.py figures + cohort summary
app.py                    Streamlit dashboard
artifacts/                generated tables, models, figures and metrics
```

## Cohort and events

Only visits where both swallowing (`Q3`) and respiratory insufficiency (`R3`)
are known are used to build landmarks. Events are:

- **PEG**: `Q3_Swallowing <= 1` or a recorded gastrostomy (`Q5b`).
- **NIV / respiratory failure**: `R3_Respiratory_Insufficiency <= 3`.
- **Death**: `F_PROACT_DEATHDATA.csv` (deduplicated by `subject_id`).

The final landmark cohort contains **6,144 subjects** and **53,705 candidate
landmarks**. After requiring at least one month of follow-up, the state-specific
training sets contain 37,395 / 3,357 / 5,480 / 2,427 landmarks (states 0–3).

## Headline validation results (180 days, patient-level CV)

| State | Event | Model AUC | Baseline AUC |
|---|---|---|---|
| 0 | PEG first | 0.831 | 0.824 |
| 0 | NIV first | 0.704 | 0.618 |
| 0 | Any PEG | 0.809 | 0.791 |
| 0 | Any NIV | 0.713 | 0.626 |
| 1 (PEG only) | Next NIV | 0.691 | 0.625 |
| 1 (PEG only) | Death | 0.702 | 0.722 |
| 2 (NIV only) | Next PEG | 0.742 | 0.713 |
| 2 (NIV only) | Death | 0.725 | 0.646 |
| 3 (PEG + NIV) | Death | 0.719 | 0.555 |

Baseline: logistic regression with age, bulbar score, FVC % predicted, ALSFRS
total and time since onset. Calibration is substantially improved by the
cross-fitted isotonic layer; see `artifacts/figures/fig_calibration_panels.png`.
The model is a research prototype and has **not** been externally validated.

## Dashboard

`streamlit run app.py` opens:

- **Current 6-month risks** and a 24-month CIF curve.
- **What-if** sliders for FVC, weight, bulbar and respiratory function.
- **Why this risk?** local LightGBM contributions (`pred_contrib`).
- **Conditional next step**: if PEG or NIV happens first, what comes next.
- **Equity and validation**: subgroup calibration, AUC/Brier table, calibration
  curves and DCA.

## Reproducibility and safety

- All splits are by patient; no future information is used.
- Event-defining treatment indicators (`Q5b`, item 12 as a treatment flag) are
  not predictors. Current ALSFRS severity scores are used only at their
  pre-event values.
- The model predicts recorded care (PEG/NIV decisions), not biological need;
  practice variation, preferences and informative censoring remain important
  limitations.

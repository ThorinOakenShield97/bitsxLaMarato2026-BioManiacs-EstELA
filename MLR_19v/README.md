# Multinomial logistic regression for competing first events

This landmark model uses PRO-ACT visit data to estimate which event is recorded first in ALS: gastrostomy, non-invasive ventilation (NIV), both in the same visit, or death. The model updates the forecast at each eligible visit. One summary outcome is ventilation recorded before or at the same time as gastrostomy.

## Patient-level holdout

The analysis splits patients by `subject_id` using seed 42. Of 5,152 patients, 3,434 were assigned to training and 1,718 to testing. On the first test visit, the AUC for ventilation before or alongside gastrostomy was **0.705** (95% CI 0.664–0.743) at six months and **0.713** (0.680–0.745) at twelve months. Cause-specific AUC treats competing events as controls and excludes patients censored before the horizon. Confidence intervals resample patients.

The [evaluation protocol](docs/holdout_2_3.md) and [full results](results/holdout_2_3_auc.md) cover Aalen–Johansen calibration, the integrated calibration index, IPCW Brier scores and IPCW confusion matrices and F1 using the prespecified highest-probability rule. This single split measures internal performance and is sensitive to the partition.

## Reproduce the analysis

From the repository root, use a Python environment with pandas, NumPy, PyArrow, statsmodels, scikit-learn, lifelines and Matplotlib. Set the path to the authorised local PRO-ACT CSVs:

```bash
export PROACT_DATA_DIR="/path/to/2026_07_28_PROACT_ALL_FORMS"
python MLR_19v/src/01_preparar_datos.py
python MLR_19v/src/02_tabla_landmarks.py
python MLR_19v/src/13_holdout_2_3.py
python MLR_19v/src/14_benchmark_peg_binario.py
```

The scripts keep intermediate Parquet files under `MLR_19v/data/processed/`. The [Lizio-inspired binary benchmark](results/benchmark_lizio_afpm.md) uses the same split. Its IPCW AUC was 0.833 (95% CI 0.792–0.871), F1 was 0.367 (0.315–0.420) and Brier score was 0.0628. The training data supplied the Youden threshold of 0.085. ALSFRS-R provides a proxy for PEG and FVC posture could not be confirmed.

## Earlier analyses and model export

David’s landmark pipeline provided the regression foundation. Zhip contributed candidate respiratory variables and a descriptive next-event analysis. Thorin contributed the L2 fallback for unstable multinomial fits and the Brier comparison with Lizio. See the [model report](results/modelo_final.md) for variable selection, ablations and limitations.

The scripts in `src/` follow this order for the earlier pipeline:

1. Run `01_preparar_datos.py`, followed by `02_tabla_persona_mes.py` and `02_tabla_landmarks.py`, to derive monthly and landmark tables.
2. Run `03_modelo_multinomial.py` for the monthly comparator, `03_modelo_landmark.py` for the landmark fit and `03b_ablacion.py` for the candidate-block ablation.
3. Scripts 04–06 examine the death window, robustness, subgroups and decision curves. Optional scripts 07–09 use VOC-ALS, Parselmouth and openpyxl for the voice analyses. See the [dataset compatibility review](docs/compatibilidad_proact_vocals.md).
4. Run `10_evento_siguiente.py` after the landmark fit to add descriptive next-event results to the model JSON. Script 11 compares out-of-fold predictions and requires the original contributors’ prediction files. Script 12 evaluates generalisation across approximate PRO-ACT source groups.
5. Run `export_web.py` when a new browser export is needed. The [export reference](web/model/README.md) describes the checks and the effect on model fingerprints.

## Applications and external validation

For the regression Streamlit app, install Streamlit and Plotly, then run `python -m streamlit run MLR_19v/app/app.py` from the repository root. The app reads exported coefficients and aggregate results. The [regression web client](web/) also uses the exported model. The [EstELA portal](../Web_Portal/README.md) uses XGBoost.

The [external validation package](external_validation/README.md) lets a participating centre run the regression model locally and return aggregate metrics with small-cell suppression. Its worked example uses synthetic data.

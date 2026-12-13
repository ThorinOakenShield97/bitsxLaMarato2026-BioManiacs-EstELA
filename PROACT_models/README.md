# PRO-ACT model comparison

This directory reproduces the four candidate models compared in the [figure guide](../README.md#guide-to-the-figures). The scripts derive visit-level predictors, split by patient and verify the split fingerprint and reference six-month training predictions.

## Reproduce the comparison

Use Python 3.14 and the authorised PRO-ACT CSV release. Set `PROACT_DIR` to the directory containing the ALSFRS, DEATHDATA, DEMOGRAPHICS, ALSHISTORY, FVC, SVC and VITALSIGNS files. From this directory, run:

```bash
export PROACT_DIR="/path/to/2026_07_28_PROACT_ALL_FORMS"
bash reproducir.sh
```

The script creates a local virtual environment, installs the pinned dependencies, fits the candidates and runs the reference checks. For the fitted seven-input predictor used by EstELA, see the [XGBoost package](../XGBoost_7v/README.md).

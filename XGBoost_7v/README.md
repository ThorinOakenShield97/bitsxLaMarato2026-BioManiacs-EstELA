# Seven-input XGBoost model

EstELA uses this frozen multiclass model to estimate the first recorded event after an eligible ALS visit. The five outcomes are gastrostomy first, ventilation first, both in the same visit, death before either treatment, and remaining event-free.

## Run a prediction

From this directory, use Python 3.14 in a virtual environment:

```bash
python -m pip install -r requirements.txt
python predict.py example.json
```

The [example](example.json) shows the required JSON keys for age, months since symptom onset, bulbar, respiratory and motor subscores, vital capacity and percentage weight change. Use JSON `null` for missing measurements. The predictor uses the fitted preprocessing settings in [the configuration](artifacts/config.json) and returns probabilities at 3, 6 and 12 months. The optional `--umbrales` flag also returns the experimental six-month classification.

## Evaluation and reproduction

The model was fitted on 2,404 PRO-ACT patients and selected using 1,031 others. A further internal evaluation used the frozen model on 1,717 patients previously examined during model comparisons. At six months, first-visit macro AUC was 0.767. The [holdout report](internal_holdout/README.md) gives class-specific results, F1, censoring rules and denominators.

With authorised access to the PRO-ACT CSVs, run the following from this directory:

```bash
python evaluar_holdout.py /path/to/2026_07_28_PROACT_ALL_FORMS
python train.py /path/to/2026_07_28_PROACT_ALL_FORMS
```

The evaluation script scores the packaged model. Training writes a separate copy under `retrained/`. For a demonstration, open the [EstELA web portal](../Web_Portal/README.md). To run the earlier Streamlit interface, install `requirements-app.txt` and run `python -m streamlit run app/app.py`.

#!/usr/bin/env python3
"""Benchmark binario tipo Lizio AF-PM: proxy de gastrostomía en 6 meses.

La pregunta es distinta del modelo principal de riesgos competitivos. Usa primera visita,
edad, subescala bulbar y FVC disponible; no cambia el modelo principal ni importa coeficientes
ni el umbral publicados por Lizio.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import confusion_matrix, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data/processed"
RES = ROOT / "results"
SEED = 42
SEED_THRESHOLD = 43
H_DAYS = 6 * 30.44
N_BOOT = 1000
VARIABLES = ["edad", "bulbar", "fvc"]
NAMES = {"edad": "Edad", "bulbar": "Subescala bulbar", "fvc": "FVC % previsto (FVC disponible; postura no identificable)"}


def prepare_design(train: pd.DataFrame, other: pd.DataFrame):
    """Imputa con medianas de train y añade indicadores de ausencia aprendidos en train."""
    medians = {}
    indicators = []
    x_train = pd.DataFrame(index=train.index)
    x_other = pd.DataFrame(index=other.index)
    for col in VARIABLES:
        med = float(train[col].median())
        medians[col] = med
        x_train[col] = train[col].fillna(med).astype(float)
        x_other[col] = other[col].fillna(med).astype(float)
        if train[col].isna().any():
            name = f"{col}_ausente"
            indicators.append(name)
            x_train[name] = train[col].isna().astype(float)
            x_other[name] = other[col].isna().astype(float)
    x_train = sm.add_constant(x_train, has_constant="add")
    x_other = sm.add_constant(x_other, has_constant="add")
    return x_train.astype(float), x_other.astype(float), {"medianas": medians, "indicadores": indicators}


def fit_logistic(train: pd.DataFrame, y: np.ndarray, other: pd.DataFrame):
    x_train, x_other, prep = prepare_design(train, other)
    if len(np.unique(y)) != 2:
        raise ValueError("El conjunto de ajuste debe contener casos y controles.")
    fit = sm.Logit(y.astype(int), x_train).fit(disp=False, maxiter=300)
    if not bool(fit.mle_retvals.get("converged", False)):
        raise RuntimeError("La regresión logística no convergió.")
    probability = np.asarray(fit.predict(x_other), dtype=float)
    return fit, probability, prep


def labels_and_censor_cohort(visits: pd.DataFrame, events: pd.DataFrame):
    baseline = visits[(visits.muestra_principal) & (visits.visita_n == 1)].copy()
    data = baseline.merge(events, on="subject_id", how="inner", suffixes=("", "_ev"))
    data["edad"] = pd.to_numeric(data.edad, errors="coerce")
    data["bulbar"] = pd.to_numeric(data.bulbar, errors="coerce")
    # AF-PM used seated FVC. PRO-ACT stores trial % predicted but not a reliable posture field;
    # keep FVC observations only and document that exact seated equivalence cannot be confirmed.
    vc = pd.to_numeric(data.vc, errors="coerce")
    data["fvc"] = vc.where(data.vc_tipo.astype(str).str.upper().eq("FVC"))
    base_day = pd.to_numeric(data.dia_primera_visita, errors="coerce")
    peg_day = pd.to_numeric(data.dia_gastro, errors="coerce")
    death_day = pd.to_numeric(data.dia_muerte, errors="coerce")
    last_day = pd.to_numeric(data.dia_ultima_visita, errors="coerce")
    peg_by_h = peg_day.notna() & ((peg_day - base_day) <= H_DAYS) & ((peg_day - base_day) >= 0)
    death_by_h = death_day.notna() & ((death_day - base_day) <= H_DAYS) & ((death_day - base_day) >= 0)
    death_after_h = death_day.notna() & ((death_day - base_day) >= H_DAYS)
    # Death before a later PEG proxy makes PEG-within-6-months a known negative.
    peg_by_h &= ~(death_by_h & (death_day < peg_day))
    peg_after_h = peg_day.notna() & ((peg_day - base_day) > H_DAYS)
    followed_h = (last_day.notna() & ((last_day - base_day) >= H_DAYS)) | death_after_h
    known = peg_by_h | peg_after_h | death_by_h | followed_h
    data["outcome"] = peg_by_h.astype(int)
    data["known_6m"] = known
    # Time used to estimate probability of remaining uncensored, with observed PEG/death as outcomes.
    peg_time = (peg_day - base_day).to_numpy(float)
    death_time = (death_day - base_day).to_numpy(float)
    last_time = (last_day - base_day).to_numpy(float)
    data["time_to_status"] = np.where(
        peg_by_h.to_numpy(), peg_time,
        np.where(death_by_h.to_numpy(), death_time,
                 np.where(known.to_numpy(), H_DAYS, last_time)))
    data["censor_event"] = ((~known) & data.time_to_status.notna()).astype(int)
    data.loc[~known, "time_to_status"] = np.minimum(data.loc[~known, "time_to_status"], H_DAYS)
    return data.reset_index(drop=True)


def km_censor(train: pd.DataFrame):
    t = train.time_to_status.to_numpy(float)
    cens = train.censor_event.to_numpy(int) == 1
    knots = np.unique(t[cens & np.isfinite(t)])
    after = {}
    survival = 1.0
    for knot in knots:
        at_risk = int((t >= knot).sum())
        d_cens = int(((t == knot) & cens).sum())
        if at_risk:
            survival *= 1 - d_cens / at_risk
        after[float(knot)] = survival

    def g(time, left=False):
        value = 1.0
        for knot in knots:
            knot = float(knot)
            if knot < time or (not left and knot <= time):
                value = after[knot]
            else:
                break
        return value
    return g


def metric_bundle(y, p, weights, threshold):
    pred = (p >= threshold).astype(int)
    cm_raw = confusion_matrix(y, pred, labels=[0, 1])
    cm_w = confusion_matrix(y, pred, labels=[0, 1], sample_weight=weights)
    tn, fp, fn, tp = cm_raw.ravel()
    tnw, fpw, fnw, tpw = cm_w.ravel()
    precision = tpw / (tpw + fpw) if tpw + fpw else 0.0
    recall = tpw / (tpw + fnw) if tpw + fnw else 0.0
    specificity = tnw / (tnw + fpw) if tnw + fpw else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"matriz_cruda": cm_raw.tolist(), "matriz_ipcw": cm_w.tolist(),
            "n_tn_fp_fn_tp": [int(tn), int(fp), int(fn), int(tp)],
            "precision_ipcw": float(precision), "sensibilidad_ipcw": float(recall),
            "especificidad_ipcw": float(specificity), "f1_ipcw": float(f1),
            "predichos_positivos": int(pred.sum())}


def main():
    visits = pd.read_parquet(PROC / "visitas.parquet")
    events = pd.read_parquet(PROC / "eventos.parquet")
    data = labels_and_censor_cohort(visits, events)
    ids = np.sort(data.subject_id.unique())
    train_ids, test_ids = train_test_split(ids, test_size=1/3, random_state=SEED, shuffle=True)
    train = data[data.subject_id.isin(train_ids)].copy().reset_index(drop=True)
    test = data[data.subject_id.isin(test_ids)].copy().reset_index(drop=True)
    train_known = train[train.known_6m].copy().reset_index(drop=True)
    test_known = test[test.known_6m].copy().reset_index(drop=True)

    fit_ids, tune_ids = train_test_split(train_ids, test_size=0.20, random_state=SEED_THRESHOLD, shuffle=True)
    fit_set, tune_set = set(fit_ids), set(tune_ids)
    fit_rows = train[train.subject_id.isin(fit_set) & train.known_6m].copy().reset_index(drop=True)
    tune_rows = train[train.subject_id.isin(tune_set) & train.known_6m].copy().reset_index(drop=True)
    _, p_tune, _ = fit_logistic(fit_rows, fit_rows.outcome.to_numpy(), tune_rows)
    y_tune = tune_rows.outcome.to_numpy(int)
    # Primary cutoff: Youden index, selected on a patient-disjoint training-only tuning subset.
    fpr, tpr, thresholds = roc_curve(y_tune, p_tune)
    valid = np.isfinite(thresholds)
    youden_idx = np.argmax((tpr - fpr)[valid])
    threshold = float(thresholds[valid][youden_idx])

    # Refit on all known patients in the 2/3 training partition; test remains untouched.
    fitted, p_test_all, prep = fit_logistic(train_known, train_known.outcome.to_numpy(), test)
    test["risk"] = p_test_all
    y = test_known.outcome.to_numpy(int)
    p = test_known.subject_id.map(test.set_index("subject_id").risk).to_numpy(float)
    g_censor = km_censor(train)
    death_delta_known = (pd.to_numeric(test_known.dia_muerte, errors="coerce") -
                         pd.to_numeric(test_known.dia_primera_visita, errors="coerce"))
    death_before_h_known = death_delta_known.notna() & death_delta_known.between(0, H_DAYS) & (test_known.outcome == 0)
    weights = []
    for i, row in test_known.iterrows():
        if int(row.outcome) == 1:
            weights.append(1 / max(g_censor(float(row.time_to_status), left=True), 1e-6))
        elif bool(death_before_h_known.iloc[i]):
            weights.append(1 / max(g_censor(float(death_delta_known.iloc[i]), left=True), 1e-6))
        else:
            weights.append(1 / max(g_censor(H_DAYS), 1e-6))
    weights = np.asarray(weights, dtype=float)
    auc = float(roc_auc_score(y, p, sample_weight=weights))
    auc_complete_case = float(roc_auc_score(y, p))
    # IPCW Brier uses zero contribution for subjects censored before 6 months; denominator is n test.
    # For Brier/censor-weighted test metrics, recompute weights from train censor model and add
    # zero-weight censored test patients (they are unknown at 6m).
    known_mask = test.known_6m.to_numpy(bool)
    all_w = np.zeros(len(test), dtype=float)
    death_delta_all = (pd.to_numeric(test.dia_muerte, errors="coerce") -
                       pd.to_numeric(test.dia_primera_visita, errors="coerce"))
    death_before_h_all = death_delta_all.notna() & death_delta_all.between(0, H_DAYS) & (test.outcome == 0)
    for i in np.flatnonzero(known_mask):
        if int(test.iloc[i].outcome) == 1:
            all_w[i] = 1 / max(g_censor(float(test.iloc[i].time_to_status), left=True), 1e-6)
        elif bool(death_before_h_all.iloc[i]):
            all_w[i] = 1 / max(g_censor(float(death_delta_all.iloc[i]), left=True), 1e-6)
        else:
            all_w[i] = 1 / max(g_censor(H_DAYS), 1e-6)
    pred_test = test.risk.to_numpy(float)
    y_all = test.outcome.to_numpy(float)
    brier_ipcw = float(np.sum(all_w * (y_all - pred_test) ** 2) / len(test))
    metric = metric_bundle(y, p, weights, threshold)
    brier_naive = float(np.mean((y - p) ** 2))
    calib_obs = float(np.sum(weights * y) / len(test))
    calib_pred = float(np.mean(pred_test))

    # Bootstrap patients from the evaluable test subset; cutoff remains frozen from training.
    rng = np.random.default_rng(SEED)
    boot_auc, boot_f1 = [], []
    for _ in range(N_BOOT):
        ix = rng.integers(0, len(y), len(y))
        if y[ix].any() and (~y[ix].astype(bool)).any():
            boot_auc.append(float(roc_auc_score(y[ix], p[ix], sample_weight=weights[ix])))
        mb = metric_bundle(y[ix], p[ix], weights[ix], threshold)
        boot_f1.append(mb["f1_ipcw"])

    output = {
        "benchmark": "logística binaria tipo AF-PM; proxy PRO-ACT de gastrostomía dentro de 6 meses",
        "predictores": VARIABLES, "imputacion": prep,
        "postura_fvc": "PRO-ACT no permite identificar de forma fiable FVC sentada; se usan FVC disponibles y se marca ausencia",
        "semilla_split": SEED, "n_cohorte": int(len(data)), "n_train": int(len(train_ids)), "n_test": int(len(test_ids)),
        "casos_train_conocidos": int(train_known.outcome.sum()), "n_train_outcome_conocido": int(len(train_known)),
        "casos_test": int(y.sum()), "n_test_outcome_conocido": int(len(test_known)),
        "n_censurados_test_antes_6m": int((~test.known_6m).sum()),
        "n_fvc_test_disponible": int(test.fvc.notna().sum()),
        "tune_threshold": {"n": int(len(tune_rows)), "casos": int(y_tune.sum()), "metodo": "Youden en subgrupo de entrenamiento (80/20 del train)", "umbral": threshold},
        "umbral_no_importado_de_lizio": True,
        "roc_auc": auc,
        "roc_auc_complete_case": auc_complete_case,
        "ic95_auc_bootstrap": [float(np.percentile(boot_auc, 2.5)), float(np.percentile(boot_auc, 97.5))],
        "threshold_test_metrics": metric,
        "ic95_f1_ipcw_bootstrap": [float(np.percentile(boot_f1, 2.5)), float(np.percentile(boot_f1, 97.5))],
        "brier_ipcw": brier_ipcw, "brier_complete_case": brier_naive,
        "risk_mean_predicted": calib_pred, "risk_observed_ipcw": calib_obs,
        "coefficients": {k: float(v) for k, v in fitted.params.items()},
        "auc_bootstrap_replicas_validas": len(boot_auc),
    }
    RES.mkdir(exist_ok=True)
    (RES / "benchmark_lizio_afpm.json").write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    cm = metric["matriz_cruda"]
    cmw = metric["matriz_ipcw"]
    report = [
        "# Benchmark binario tipo Lizio AF-PM en PRO-ACT", "",
        "Modelo paralelo de regresión logística: edad, subescala bulbar y FVC% disponible en la primera visita; objetivo = primera detección PRO-ACT de gastrostomía en 6 meses.", "",
        "## Cohorte y partición", "",
        f"Pacientes elegibles: {len(data):,}; train: {len(train_ids):,}; test: {len(test_ids):,} (semilla {SEED}).",
        f"Train con desenlace conocido: {len(train_known):,}, casos {int(train_known.outcome.sum()):,}. Test con desenlace conocido: {len(test_known):,}, casos {int(y.sum()):,}; censurados antes de 6 meses: {int((~test.known_6m).sum()):,}.",
        f"FVC disponible en primera visita de test: {int(test.fvc.notna().sum()):,}/{len(test):,}. El archivo PRO-ACT no permite confirmar que las mediciones sean sentadas como en Lizio.", "",
        "Los casos son gastrostomía por Q3 ≤ 1 o Q5b informado detectada en visita dentro de 182,64 días. Un evento después de 6 meses, muerte antes de 6 meses o seguimiento hasta 6 meses sin evento son controles. Censurados sin evento antes de 6 meses se excluyen. La fecha es de detección por ALSFRS-R, no necesariamente la fecha real de colocación.", "",
        "## Discriminación y calibración", "",
        f"- ROC AUC temporal IPCW: **{auc:.3f}** (IC95% bootstrap por paciente {output['ic95_auc_bootstrap'][0]:.3f}–{output['ic95_auc_bootstrap'][1]:.3f}); complete-case sin ponderar: {auc_complete_case:.3f}.",
        f"- Brier IPCW: **{brier_ipcw:.4f}**; Brier complete-case descriptivo: {brier_naive:.4f}.",
        f"- Riesgo medio predicho: {calib_pred:.3f}; incidencia ponderada IPCW observada: {calib_obs:.3f}.", "",
        "## Clasificación", "",
        f"Umbral Youden elegido solo en submuestra de entrenamiento (n={len(tune_rows)}, casos={int(y_tune.sum())}): **{threshold:.3f}**. No se usó el umbral publicado por Lizio.",
        f"En test: precisión IPCW {metric['precision_ipcw']:.3f}; sensibilidad {metric['sensibilidad_ipcw']:.3f}; especificidad {metric['especificidad_ipcw']:.3f}; F1 IPCW **{metric['f1_ipcw']:.3f}** (IC95% bootstrap {output['ic95_f1_ipcw_bootstrap'][0]:.3f}–{output['ic95_f1_ipcw_bootstrap'][1]:.3f}).", "",
        "Matriz cruda (filas = observado, columnas = predicho; [negativo, positivo]):", "",
        "| Observado \\ Predicho | No PEG ≤6m | PEG ≤6m |", "|---|---:|---:|",
        f"| No PEG ≤6m | {cm[0][0]} | {cm[0][1]} |", f"| PEG ≤6m | {cm[1][0]} | {cm[1][1]} |", "",
        "Matriz ponderada IPCW (los valores pueden ser decimales):", "",
        "| Observado \\ Predicho | No PEG ≤6m | PEG ≤6m |", "|---|---:|---:|",
        f"| No PEG ≤6m | {cmw[0][0]:.1f} | {cmw[0][1]:.1f} |", f"| PEG ≤6m | {cmw[1][0]:.1f} | {cmw[1][1]:.1f} |", "",
        "## Comparabilidad y límites", "",
        "Es un benchmark, no una réplica exacta: el desenlace PRO-ACT es un proxy clínico basado en ALSFRS-R y su fecha puede retrasar la colocación; la postura de FVC no es verificable; PRO-ACT procede de ensayos y Lizio de centros clínicos. Por tanto, las métricas no se comparan como si fueran una validación externa directa. La partición ya fue usada para el análisis principal; este benchmark es exploratorio y una confirmación requerirá test nuevo no examinado o cohorte externa.", "",
    ]
    (RES / "benchmark_lizio_afpm.md").write_text("\n".join(report), encoding="utf-8")
    print(f"Guardado: {RES / 'benchmark_lizio_afpm.md'} y benchmark_lizio_afpm.json")


if __name__ == "__main__":
    main()

import pickle
import numpy as np
import pandas as pd
import lightgbm as lgb

from config import MODEL_DIR, MODEL_FEATURES, CLASS_NAMES, STATE_NAMES
from cif import make_grid, cif_curve_arrays

CAL_HORIZONS = [3, 6, 12, 24]


def load_models():
    models = {}
    for s in [0, 1, 2, 3]:
        path = MODEL_DIR / f"state{s}.txt"
        if path.exists():
            models[s] = lgb.Booster(model_file=str(path))
    return models


def load_calibrators():
    p = MODEL_DIR / "calibrators.pkl"
    if not p.exists():
        return {}
    with open(p, "rb") as f:
        return pickle.load(f)


def _calibrate(cal, state, cause, h, raw):
    ir = cal.get((state, cause, h))
    if ir is None:
        return float(raw)
    try:
        return float(np.clip(ir.predict(np.array([raw]))[0], 0.0, 1.0))
    except Exception:
        return float(raw)


def state_class_keys(state):
    return {
        0: {"peg": "peg", "niv": "niv", "both": "both", "death": "death"},
        1: {"niv": "next_niv", "death": "next_death"},
        2: {"peg": "next_peg", "death": "next_death"},
        3: {"death": "next_death"},
    }[state]


def predict_risks_calibrated(models, cal, row, state, horizons=(6, 12, 24)):
    raw = predict_risks(models[state], row, state, horizons=horizons)
    keys = state_class_keys(state)
    out = {}
    for cls, cause in keys.items():
        for h in horizons:
            out[f"{cls}_{h}m"] = _calibrate(cal, state, cause, h, raw[f"{cls}_{h}m"])
    for h in horizons:
        total = sum(out[f"{cls}_{h}m"] for cls in keys)
        out[f"eventfree_{h}m"] = float(np.clip(1.0 - total, 0.0, 1.0))
    return out


def calibrate_curve(curve, cal, state):
    out = curve.copy()
    keys = state_class_keys(state)
    for cls, cause in keys.items():
        y = out[f"cif_{cls}"].to_numpy(float)
        mapped = {}
        for h in CAL_HORIZONS:
            ir = cal.get((state, cause, h))
            mapped[h] = (np.clip(ir.predict(y), 0, 1) if ir is not None
                         else y.copy())
        vals = np.zeros(len(out))
        for i, m in enumerate(out["month"].to_numpy(float)):
            if m <= 3:
                v = mapped[3][i]
            elif m < 6:
                w = (m - 3) / 3.0
                v = (1 - w) * mapped[3][i] + w * mapped[6][i]
            elif m < 12:
                w = (m - 6) / 6.0
                v = (1 - w) * mapped[6][i] + w * mapped[12][i]
            elif m < 24:
                w = (m - 12) / 12.0
                v = (1 - w) * mapped[12][i] + w * mapped[24][i]
            else:
                v = mapped[24][i]
            vals[i] = v
        out[f"cif_{cls}"] = np.maximum.accumulate(vals)
    total = sum(out[f"cif_{cls}"] for cls in keys)
    out["event_free"] = np.clip(1.0 - total, 0.0, 1.0)
    return out


def predict_curve(model, row, state, months=24):
    base = pd.DataFrame([row]).reset_index(drop=True)
    grid = make_grid(base, months=months)
    P = np.asarray(model.predict(grid[MODEL_FEATURES]), dtype=float)
    curve = cif_curve_arrays(P, months, CLASS_NAMES[state])
    return curve, P, grid


def predict_risks(model, row, state, horizons=(6, 12, 24)):
    curve, P, _ = predict_curve(model, row, state, months=max(horizons))
    out = {}
    for h in horizons:
        r = curve[curve["month"] == h]
        if r.empty:
            continue
        for c in CLASS_NAMES[state][1:]:
            out[f"{c}_{h}m"] = float(r[f"cif_{c}"].iloc[0])
        out[f"eventfree_{h}m"] = float(r["event_free"].iloc[0])
    return out


def explain_contrib(model, row, state, class_name, months=6, top=8):
    base = pd.DataFrame([row]).reset_index(drop=True)
    grid = make_grid(base, months=months)
    X = grid[MODEL_FEATURES]
    P = np.asarray(model.predict(X), dtype=float)
    raw = np.asarray(model.predict(X, pred_contrib=True), dtype=float)
    n_classes = len(CLASS_NAMES[state])
    contrib = raw.reshape(months, n_classes, len(MODEL_FEATURES) + 1)
    p_event = P[:, 1:].sum(axis=1)
    p_none = 1.0 - p_event
    S_before = np.concatenate([[1.0], np.cumprod(p_none)[:-1]])
    w = S_before / max(S_before.sum(), 1e-9)
    cidx = CLASS_NAMES[state].index(class_name)
    score = (contrib[:, cidx, :] * w[:, None]).sum(axis=0)
    df = pd.DataFrame({
        "feature": MODEL_FEATURES + ["baseline (bias)"],
        "contribution": score,
    })
    df["abs"] = df["contribution"].abs()
    return df.sort_values("abs", ascending=False).head(top).drop(columns="abs")


def example_subjects(lm):
    need = ["subject_id", "t", "state", "t_peg", "t_niv", "t_death", "t_censor"]
    d = lm[need].copy()
    nvis = d.groupby("subject_id").size()
    out = {}
    tp = d["t_peg"].to_numpy(float)
    tn = d["t_niv"].to_numpy(float)
    td = d["t_death"].to_numpy(float)
    first = np.minimum.reduce([tp, tn, td])
    diff_peg_niv = np.full(len(d), np.inf)
    _both = np.isfinite(tp) & np.isfinite(tn)
    diff_peg_niv[_both] = np.abs(tp[_both] - tn[_both])
    cands = {
        "PEG first": (np.isfinite(tp) & (tp == first) & (tp < tn - 1e-6)
                      & (tp < td - 1e-6)),
        "NIV first": (np.isfinite(tn) & (tn == first) & (tn < tp - 1e-6)
                      & (tn < td - 1e-6)),
        "Both at the same visit": _both & (diff_peg_niv < 1e-6),
        "Death first": (np.isfinite(td) & (td == first) & (td < tp - 1e-6)
                        & (td < tn - 1e-6)),
        "No PEG / NIV / death observed": (~np.isfinite(tp) & ~np.isfinite(tn)
                                           & ~np.isfinite(td)),
    }
    for label, mask in cands.items():
        sub = d[mask].copy()
        if sub.empty:
            continue
        sub = sub[sub["subject_id"].map(nvis) >= 2]
        if sub.empty:
            continue
        sub = sub[sub["t"] >= 0]
        if sub.empty:
            continue
        sid = int(sub.sort_values("t").iloc[0]["subject_id"])
        out[label] = sid
    return out


def subject_visits(lm, subject_id):
    cols = ["subject_id", "t", "state", "t_peg", "t_niv", "t_death", "t_censor",
            "age_at_visit", "sex_male", "onset_bulbar", "onset_limb",
            "months_since_onset", "Q1_Speech", "Q2_Salivation", "Q3_Swallowing",
            "Q10_Respiratory", "R1_Dyspnea", "R2_Orthopnea",
            "R3_Respiratory_Insufficiency", "alsfrs_total10", "bulbar",
            "respiratory_r", "vent_pct_last", "weight_kg_last", "bmi_last",
            "months_since_peg", "months_since_niv", "had_peg", "had_niv"]
    cols = [c for c in dict.fromkeys(cols) if c in lm.columns]
    d = lm[lm["subject_id"] == subject_id][cols].copy()
    return d.sort_values("t").reset_index(drop=True)


def with_overrides(row, **kwargs):
    r = row.copy()
    for k, v in kwargs.items():
        r[k] = v
    return r

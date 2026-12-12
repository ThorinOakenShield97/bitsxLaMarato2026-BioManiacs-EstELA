import argparse
import gc
import json
import pickle
import time
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.model_selection import GroupKFold
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
from sklearn.isotonic import IsotonicRegression

from config import (
    ARTIFACT_DIR, MODEL_DIR, MODEL_FEATURES, CLASS_NAMES, STATE_NAMES,
    LIGHTGBM_PARAMS, PRIMARY_HORIZON_DAYS, RANDOM_STATE, MONTH,
)
from cif import make_grid, cif_from_grid
from metrics_utils import (
    add_observed, surv_array, safe_surv_metrics, calibration_table,
    dca_table, multiclass_metrics, subgroup_calibration, ipcw_weights,
)

H = PRIMARY_HORIZON_DAYS
MONTHS = 24
CAL_HORIZONS = [3, 6, 12, 24]
BASE_FEATURES = [
    "age_at_visit", "bulbar", "vent_pct_last", "alsfrs_total10",
    "months_since_onset",
]
CAUSES = {
    0: ["peg", "niv", "both", "anypeg", "anyniv"],
    1: ["next_niv", "next_death"],
    2: ["next_peg", "next_death"],
    3: ["next_death"],
}
PRIMARY_RISK = {
    0: ("anypeg", "cif_anypeg_6m"),
    1: ("next_niv", "cif_niv_6m"),
    2: ("next_peg", "cif_peg_6m"),
    3: ("next_death", "cif_death_6m"),
}


def _jsonable(x):
    if isinstance(x, dict):
        return {k: _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    return x


def cc_auc(df, cause, risk_col):
    y = df[f"d_{cause}"].to_numpy(int)
    mask = df["known"].to_numpy(bool)
    if mask.sum() == 0 or len(np.unique(y[mask])) < 2:
        return np.nan
    return float(roc_auc_score(y[mask], df.loc[mask, risk_col]))


def cause_risk_col(cause, h):
    base = cause[5:] if cause.startswith("next_") else cause
    return f"cif_{base}_{h}m"


def fit_calibrators(oof, state):
    cal = {}
    for cause in CAUSES[state]:
        u = oof[f"u_{cause}"].to_numpy(float)
        d = oof[f"d_{cause}"].to_numpy(int)
        for h in CAL_HORIZONS:
            rcol = cause_risk_col(cause, h)
            if rcol not in oof.columns:
                continue
            Hh = h * MONTH
            w_event, _ = ipcw_weights(u, d, Hh)
            if np.nansum(w_event) <= 0:
                continue
            x = oof[rcol].to_numpy(float)
            cal_col = f"cal_{cause}_{h}m"
            oof[cal_col] = np.nan
            folds = sorted(oof["fold"].unique())
            for f in folds:
                tr = oof["fold"].to_numpy() != f
                va = ~tr
                if tr.sum() < 50 or np.unique(w_event[tr]).size < 2:
                    continue
                ir = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip")
                try:
                    ir.fit(x[tr], w_event[tr])
                except Exception:
                    continue
                oof.loc[va, cal_col] = ir.predict(x[va])
            oof[cal_col] = oof[cal_col].fillna(oof[rcol])
            ir = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip")
            try:
                ir.fit(x, w_event)
                cal[(state, cause, h)] = ir
            except Exception:
                pass
    return oof, cal


def fit_fold_model(pp, tr_mask, val_base, state, rounds):
    ytr = pp.loc[tr_mask, "class_idx"].to_numpy(int)
    n_classes = len(CLASS_NAMES[state])
    if len(np.unique(ytr)) != n_classes:
        raise RuntimeError(f"state {state}: missing classes in fold: {np.unique(ytr)}")
    model = lgb.LGBMClassifier(**LIGHTGBM_PARAMS, n_estimators=rounds,
                               num_class=n_classes)
    model.fit(pp.loc[tr_mask, MODEL_FEATURES], ytr)
    grid = make_grid(val_base, months=MONTHS)
    P = model.predict_proba(grid[MODEL_FEATURES])
    return cif_from_grid(grid, P, CLASS_NAMES[state], months=MONTHS)


def fit_fold_baseline(base, tr_subs, va_subs, causes):
    tr = base[base["subject_id"].isin(tr_subs) & base["known"]].copy()
    va = base[base["subject_id"].isin(va_subs)].copy()
    if tr.empty or va.empty:
        return None
    rows = []
    for cause in causes:
        y = tr[f"d_{cause}"].to_numpy(int)
        if len(np.unique(y)) < 2:
            continue
        pipe = make_pipeline(
            SimpleImputer(strategy="median"),
            StandardScaler(),
            LogisticRegression(max_iter=2000, C=1.0, random_state=RANDOM_STATE),
        )
        pipe.fit(tr[BASE_FEATURES], y)
        r = pipe.predict_proba(va[BASE_FEATURES])[:, 1]
        rows.append(pd.DataFrame({
            "subject_id": va["subject_id"].to_numpy(),
            "t": va["t"].to_numpy(),
            "cause": cause,
            "base_risk": r,
        }))
    if not rows:
        return None
    return pd.concat(rows, ignore_index=True)


def train_state(state, rounds, n_splits=5):
    t0 = time.time()
    pp = pd.read_parquet(ARTIFACT_DIR / f"person_period_state{state}.parquet")
    pp[MODEL_FEATURES] = pp[MODEL_FEATURES].astype(np.float32)
    pp["class_idx"] = pp["class_idx"].astype(np.int16)
    pp["subject_id"] = pp["subject_id"].astype(np.int64)

    lm = pd.read_parquet(ARTIFACT_DIR / "landmarks.parquet", columns=[
        "subject_id", "t", "state", "t_peg", "t_niv", "t_death", "t_censor",
        "age_at_visit", "onset_bulbar", "onset_limb", "sex_male", "bulbar",
    ])
    lm = lm[lm["state"] == state].copy()

    base = pp[pp["horizon_month"] == 0].copy().reset_index(drop=True)
    base = base.merge(
        lm[["subject_id", "t", "state", "t_peg", "t_niv", "t_death"]],
        on=["subject_id", "t", "state"], how="left", validate="one_to_one")
    base = add_observed(base, H=H)
    print(f"state {state}: train rows={len(pp):,} landmarks={len(base):,} "
          f"subjects={pp.subject_id.nunique():,}", flush=True)

    subs = np.array(sorted(pp["subject_id"].unique()))
    gkf = GroupKFold(n_splits=n_splits)
    folds = list(gkf.split(subs, groups=subs))

    oofs = []
    base_preds = []
    for fold, (tr_idx, va_idx) in enumerate(folds):
        tr_subs = subs[tr_idx]
        va_subs = subs[va_idx]
        tr_mask = pp["subject_id"].isin(tr_subs).to_numpy()
        val_base = base[base["subject_id"].isin(va_subs)].reset_index(drop=True)
        cif = fit_fold_model(pp, tr_mask, val_base, state, rounds)
        cif["fold"] = fold
        oofs.append(cif)
        bp = fit_fold_baseline(base, tr_subs, va_subs, CAUSES[state])
        if bp is not None:
            bp["fold"] = fold
            base_preds.append(bp)
        print(f"  state {state} fold {fold}: val landmarks={len(cif):,} "
              f"({time.time()-t0:.0f}s)", flush=True)
        gc.collect()

    oof = pd.concat(oofs, ignore_index=True)
    oof = oof.merge(lm, on=["subject_id", "t", "state"], how="left",
                    validate="one_to_one")
    oof = add_observed(oof, H=H)

    if state == 0:
        for h in CAL_HORIZONS:
            oof[f"cif_anypeg_{h}m"] = oof[f"cif_peg_{h}m"] + oof[f"cif_both_{h}m"]
            oof[f"cif_anyniv_{h}m"] = oof[f"cif_niv_{h}m"] + oof[f"cif_both_{h}m"]

    if base_preds:
        bp = pd.concat(base_preds, ignore_index=True)
        bp = bp.pivot_table(index=["subject_id", "t"], columns="cause",
                            values="base_risk", aggfunc="mean").reset_index()
        bp.columns = ["subject_id", "t"] + [f"base_{c}_6m" for c in bp.columns[2:]]
        oof = oof.merge(bp, on=["subject_id", "t"], how="left")
    oof, cal = fit_calibrators(oof, state)
    oof.to_parquet(ARTIFACT_DIR / f"oof_state{state}.parquet", index=False)

    metrics = {
        "state": state,
        "state_name": STATE_NAMES[state],
        "n_train_rows": int(len(pp)),
        "n_landmarks": int(len(oof)),
        "n_known": int(oof["known"].sum()),
        "n_subjects": int(pp["subject_id"].nunique()),
        "event_rate": float((oof.loc[oof["known"], "obs_class"] > 0).mean()),
    }
    for cause in CAUSES[state]:
        risk_col = cause_risk_col(cause, 6)
        if risk_col not in oof.columns:
            continue
        metrics[f"auc_{cause}_cc"] = cc_auc(oof, cause, risk_col)
        surv = surv_array(oof, cause)
        sm = safe_surv_metrics(surv, surv, oof[risk_col].to_numpy(float), times=(H,))
        for k, v in sm.items():
            metrics[f"{k}_{cause}"] = v
        bcol = f"base_{cause}_6m"
        if bcol in oof.columns:
            metrics[f"baseline_auc_{cause}_cc"] = cc_auc(oof, cause, bcol)
        tab, slope, intercept = calibration_table(oof, cause, risk_col, H=H)
        metrics[f"cal_slope_{cause}"] = slope
        metrics[f"cal_intercept_{cause}"] = intercept
        tab.insert(0, "cause", cause)
        tab.insert(0, "state", state)
        tab.to_csv(ARTIFACT_DIR / f"calibration_state{state}_{cause}.csv", index=False)
        cal_col = f"cal_{cause}_6m"
        if cal_col in oof.columns:
            w_event, _ = ipcw_weights(oof[f"u_{cause}"], oof[f"d_{cause}"], H)
            metrics[f"brier_{cause}_cal"] = float(
                np.mean((oof[cal_col].to_numpy(float) - w_event) ** 2))
            metrics[f"auc_{cause}_cal"] = cc_auc(oof, cause, cal_col)
            tab2, slope2, int2 = calibration_table(oof, cause, cal_col, H=H)
            metrics[f"cal_slope_{cause}_calibrated"] = slope2
            metrics[f"cal_intercept_{cause}_calibrated"] = int2
            tab2.insert(0, "cause", cause)
            tab2.insert(0, "state", state)
            tab2.to_csv(
                ARTIFACT_DIR / f"calibration_state{state}_{cause}_calibrated.csv",
                index=False)

    if state == 0:
        metrics.update(multiclass_metrics(oof, 0, H=H))
        dca = dca_table(oof, "cif_anypeg_6m", H=H, cause="anypeg")
        dca.to_csv(ARTIFACT_DIR / "dca_state0_anypeg.csv", index=False)
        dca_cal = dca_table(oof, "cal_anypeg_6m", H=H, cause="anypeg")
        dca_cal.to_csv(ARTIFACT_DIR / "dca_state0_anypeg_calibrated.csv", index=False)
        sub = subgroup_calibration(oof, "cif_anypeg_6m", H=H, cause="anypeg")
        sub.insert(0, "state", 0)
        sub.to_csv(ARTIFACT_DIR / "subgroups_state0_anypeg.csv", index=False)
        sub_cal = subgroup_calibration(oof, "cal_anypeg_6m", H=H, cause="anypeg")
        sub_cal.insert(0, "state", 0)
        sub_cal.to_csv(ARTIFACT_DIR / "subgroups_state0_anypeg_calibrated.csv",
                       index=False)
    else:
        metrics.update(multiclass_metrics(oof, state, H=H))
        sub_cause = PRIMARY_RISK[state][0]
        sub_risk = PRIMARY_RISK[state][1]
        sub = subgroup_calibration(oof, sub_risk, H=H, cause=sub_cause)
        sub.insert(0, "state", state)
        sub.to_csv(ARTIFACT_DIR / f"subgroups_state{state}.csv", index=False)
        sub_cal = subgroup_calibration(
            oof, f"cal_{sub_cause}_6m", H=H, cause=sub_cause)
        sub_cal.insert(0, "state", state)
        sub_cal.to_csv(ARTIFACT_DIR / f"subgroups_state{state}_calibrated.csv",
                       index=False)

    print(f"state {state}: fitting final model on all rows ...", flush=True)
    n_classes = len(CLASS_NAMES[state])
    final = lgb.LGBMClassifier(**LIGHTGBM_PARAMS, n_estimators=rounds,
                               num_class=n_classes)
    final.fit(pp[MODEL_FEATURES], pp["class_idx"].to_numpy(int))
    final.booster_.save_model(str(MODEL_DIR / f"state{state}.txt"))
    imp = pd.DataFrame({
        "feature": final.feature_name_,
        "gain": final.booster_.feature_importance("gain"),
        "split": final.booster_.feature_importance("split"),
    }).sort_values("gain", ascending=False)
    imp.to_csv(MODEL_DIR / f"feature_importance_state{state}.csv", index=False)
    meta = {
        "state": state,
        "state_name": STATE_NAMES[state],
        "classes": CLASS_NAMES[state],
        "features": MODEL_FEATURES,
        "rounds": rounds,
        "months": MONTHS,
        "horizon_days": H,
        "params": LIGHTGBM_PARAMS,
        "n_rows": int(len(pp)),
        "n_subjects": int(pp["subject_id"].nunique()),
    }
    with open(MODEL_DIR / f"state{state}_meta.json", "w") as f:
        json.dump(_jsonable(meta), f, indent=2)

    with open(ARTIFACT_DIR / f"metrics_state{state}.json", "w") as f:
        json.dump(_jsonable(metrics), f, indent=2)
    print(f"state {state} done in {time.time()-t0:.0f}s", flush=True)
    del pp, oof, base, lm, final
    gc.collect()
    return metrics, cal


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--states", default="0,1,2,3")
    ap.add_argument("--rounds", type=int, default=100)
    ap.add_argument("--rounds0", type=int, default=100)
    ap.add_argument("--splits", type=int, default=5)
    args = ap.parse_args()
    states = [int(s) for s in args.states.split(",") if s.strip() != ""]
    all_metrics = {}
    all_cal = {}
    for s in states:
        rounds = args.rounds0 if s == 0 else args.rounds
        m, cal = train_state(s, rounds, n_splits=args.splits)
        all_metrics[str(s)] = m
        all_cal.update(cal)
        with open(ARTIFACT_DIR / "metrics.json", "w") as f:
            json.dump(_jsonable(all_metrics), f, indent=2)
    with open(MODEL_DIR / "calibrators.pkl", "wb") as f:
        pickle.dump(all_cal, f)


if __name__ == "__main__":
    main()

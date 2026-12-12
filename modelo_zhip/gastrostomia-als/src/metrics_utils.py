import numpy as np
import pandas as pd
from sklearn.metrics import log_loss, roc_auc_score
from sksurv.util import Surv
from sksurv.metrics import cumulative_dynamic_auc, brier_score, concordance_index_ipcw
import statsmodels.api as sm
from lifelines import KaplanMeierFitter

from config import EPS, CLASS_NAMES


def add_observed(pred, H=180):
    p = pred.copy()
    t = p["t"].to_numpy(float)
    tp = p["t_peg"].to_numpy(float)
    tn = p["t_niv"].to_numpy(float)
    td = p["t_death"].to_numpy(float)
    tc = p["t_censor"].to_numpy(float)
    u_peg = np.minimum.reduce([tp, tn, td, tc]) - t
    d_peg = ((tp < tn - EPS) & (tp < td - EPS) & (tp <= tc + EPS) & np.isfinite(tp)).astype(int)
    u_niv = np.minimum.reduce([tn, tp, td, tc]) - t
    d_niv = ((tn < tp - EPS) & (tn < td - EPS) & (tn <= tc + EPS) & np.isfinite(tn)).astype(int)
    tie = np.zeros(len(tp), dtype=bool)
    _m = np.isfinite(tp) & np.isfinite(tn)
    tie[_m] = np.abs(tp[_m] - tn[_m]) < EPS
    u_both = np.minimum.reduce([tp, td, tc]) - t
    d_both = (tie & (tp < td - EPS) & (tp <= tc + EPS) & np.isfinite(tp)).astype(int)
    u_death = np.minimum.reduce([td, tp, tn, tc]) - t
    d_death = ((td < tp - EPS) & (td < tn - EPS) & (td <= tc + EPS) & np.isfinite(td)).astype(int)
    u_anypeg = np.minimum.reduce([tp, td, tc]) - t
    d_anypeg = ((tp <= tc + EPS) & (tp < td - EPS) & np.isfinite(tp)).astype(int)
    u_anyniv = np.minimum.reduce([tn, td, tc]) - t
    d_anyniv = ((tn <= tc + EPS) & (tn < td - EPS) & np.isfinite(tn)).astype(int)
    u_next_niv = np.minimum.reduce([tn, td, tc]) - t
    d_next_niv = ((tn < td - EPS) & (tn <= tc + EPS) & np.isfinite(tn)).astype(int)
    u_next_peg = np.minimum.reduce([tp, td, tc]) - t
    d_next_peg = ((tp < td - EPS) & (tp <= tc + EPS) & np.isfinite(tp)).astype(int)
    u_next_death = np.minimum.reduce([td, tp, tn, tc]) - t
    d_next_death = ((td < tp - EPS) & (td < tn - EPS) & (td <= tc + EPS)
                    & np.isfinite(td)).astype(int)

    state = p["state"].to_numpy(int)
    is0 = state == 0
    is1 = state == 1
    is2 = state == 2
    is3 = state == 3
    if is1.any():
        m = is1
        u_next_death[m] = np.minimum.reduce([tn[m], td[m], tc[m]]) - t[m]
        d_next_death[m] = ((td[m] < tn[m] - EPS) & (td[m] <= tc[m] + EPS)
                           & np.isfinite(td[m])).astype(int)
    if is2.any():
        m = is2
        u_next_death[m] = np.minimum.reduce([tp[m], td[m], tc[m]]) - t[m]
        d_next_death[m] = ((td[m] < tp[m] - EPS) & (td[m] <= tc[m] + EPS)
                           & np.isfinite(td[m])).astype(int)
    if is3.any():
        m = is3
        u_next_death[m] = td[m] - t[m]
        d_next_death[m] = ((td[m] <= tc[m] + EPS) & np.isfinite(td[m])).astype(int)

    for name, u, d in [
        ("peg", u_peg, d_peg), ("niv", u_niv, d_niv), ("both", u_both, d_both),
        ("death", u_death, d_death), ("anypeg", u_anypeg, d_anypeg),
        ("anyniv", u_anyniv, d_anyniv), ("next_niv", u_next_niv, d_next_niv),
        ("next_peg", u_next_peg, d_next_peg), ("next_death", u_next_death, d_next_death),
    ]:
        p[f"u_{name}"] = np.where(np.isfinite(u), u, np.inf)
        p[f"d_{name}"] = d

    u_next = np.full(len(p), np.inf)
    if is0.any():
        u_next[is0] = np.minimum.reduce(
            [u_peg[is0], u_niv[is0], u_both[is0], u_death[is0]])
    if is1.any():
        u_next[is1] = np.minimum.reduce([u_next_niv[is1], u_next_death[is1]])
    if is2.any():
        u_next[is2] = np.minimum.reduce([u_next_peg[is2], u_next_death[is2]])
    if is3.any():
        u_next[is3] = u_next_death[is3]
    any_event = np.zeros(len(p), dtype=bool)
    if is0.any():
        any_event[is0] = ((d_peg[is0] | d_niv[is0] | d_both[is0] | d_death[is0]) == 1)
    if is1.any():
        any_event[is1] = ((d_next_niv[is1] | d_next_death[is1]) == 1)
    if is2.any():
        any_event[is2] = ((d_next_peg[is2] | d_next_death[is2]) == 1)
    if is3.any():
        any_event[is3] = (d_next_death[is3] == 1)
    p["u_next"] = np.where(np.isfinite(u_next), u_next, np.inf)
    p["known"] = ((p["u_next"] <= H) & any_event) | ((tc - t) >= H)
    p["obs_class"] = 0
    if is0.any():
        p.loc[is0, "obs_class"] = np.select(
            [d_both[is0].astype(bool), d_peg[is0].astype(bool),
             d_niv[is0].astype(bool), d_death[is0].astype(bool)],
            [3, 1, 2, 4], default=0)
    if is1.any():
        p.loc[is1, "obs_class"] = np.select(
            [d_next_niv[is1].astype(bool), d_next_death[is1].astype(bool)],
            [1, 2], default=0)
    if is2.any():
        p.loc[is2, "obs_class"] = np.select(
            [d_next_peg[is2].astype(bool), d_next_death[is2].astype(bool)],
            [1, 2], default=0)
    if is3.any():
        p.loc[is3, "obs_class"] = np.where(d_next_death[is3].astype(bool), 1, 0)
    p.loc[~p["known"], "obs_class"] = -1
    return p


def surv_array(pred, cause):
    u = np.maximum(pred[f"u_{cause}"].to_numpy(float), 0.1)
    d = pred[f"d_{cause}"].to_numpy(bool)
    return Surv.from_arrays(d, u)


def safe_surv_metrics(train_surv, test_surv, risk, times=(180,)):
    out = {}
    try:
        auc, _ = cumulative_dynamic_auc(train_surv, test_surv, risk, times=times)
        out["auc"] = float(np.asarray(auc).ravel()[0])
    except Exception:
        out["auc"] = np.nan
    try:
        _, bs = brier_score(train_surv, test_surv, risk, times=times)
        out["brier"] = float(np.asarray(bs).ravel()[0])
    except Exception:
        out["brier"] = np.nan
    try:
        out["cindex"] = float(concordance_index_ipcw(
            train_surv, test_surv, risk, tau=float(max(times)))[0])
    except Exception:
        out["cindex"] = np.nan
    return out


def ipcw_weights(u, d, H):
    u = np.asarray(u, float)
    d = np.asarray(d, int)
    ok = np.isfinite(u)
    u = np.where(ok, u, H + 1.0)
    km = KaplanMeierFitter()
    try:
        km.fit(u, event_observed=(1 - d).astype(bool))
        G_u = np.maximum(km.predict(u).to_numpy(float), 1e-6)
        G_H = float(np.maximum(km.predict(np.array([H])).to_numpy(float)[0], 1e-6))
    except Exception:
        G_u = np.ones_like(u)
        G_H = 1.0
    w_event = d * (u <= H) / G_u
    w_none = (u > H) / G_H
    return w_event, w_none


def calibration_table(pred, cause, risk_col, H=180, bins=10):
    m = pred.copy()
    w_event, w_none = ipcw_weights(m[f"u_{cause}"], m[f"d_{cause}"], H)
    m["_y"] = w_event
    m["_risk"] = m[risk_col].clip(0, 1)
    try:
        m["_bin"] = pd.qcut(m["_risk"], bins, duplicates="drop")
    except Exception:
        m["_bin"] = pd.cut(m["_risk"], bins)
    tab = m.groupby("_bin", observed=True).agg(
        n=("_risk", "size"), pred=("_risk", "mean"), obs=("_y", "mean"),
        pred_min=("_risk", "min"), pred_max=("_risk", "max"),
    ).reset_index()
    tab["_bin"] = tab["_bin"].astype(str)
    try:
        xb = np.log(np.clip(tab["pred"].to_numpy(float), 1e-5, 1 - 1e-5) /
                    (1 - np.clip(tab["pred"].to_numpy(float), 1e-5, 1 - 1e-5)))
        fit = sm.WLS(tab["obs"].to_numpy(float), sm.add_constant(xb),
                     weights=tab["n"].to_numpy(float)).fit()
        slope = float(fit.params[1]); intercept = float(fit.params[0])
    except Exception:
        slope = np.nan; intercept = np.nan
    tab["cal_error"] = tab["obs"] - tab["pred"]
    return tab, slope, intercept


def dca_table(pred, risk_col, H=180, thresholds=None, cause="anypeg"):
    m = pred
    w_event, w_none = ipcw_weights(m[f"u_{cause}"], m[f"d_{cause}"], H)
    risk = m[risk_col].to_numpy(float)
    if thresholds is None:
        thresholds = np.arange(0.01, 0.81, 0.01)
    rows = []
    n = len(m)
    for pt in thresholds:
        treat = risk >= pt
        nb = (w_event[treat].sum() - w_none[treat].sum() * pt / (1 - pt)) / n
        nb_all = (w_event.sum() - w_none.sum() * pt / (1 - pt)) / n
        rows.append({"threshold": pt, "net_benefit": nb, "treat_all": nb_all,
                     "treat_none": 0.0, "pct_treated": treat.mean()})
    return pd.DataFrame(rows)


def multiclass_metrics(pred, state, H=180):
    m = pred[pred["known"]].copy()
    if m.empty:
        return {}
    if state == 0:
        prob_cols = ["eventfree_6m", "cif_peg_6m", "cif_niv_6m",
                     "cif_both_6m", "cif_death_6m"]
    elif state == 1:
        prob_cols = ["eventfree_6m", "cif_niv_6m", "cif_death_6m"]
    elif state == 2:
        prob_cols = ["eventfree_6m", "cif_peg_6m", "cif_death_6m"]
    else:
        prob_cols = ["eventfree_6m", "cif_death_6m"]
    labels = list(range(len(prob_cols)))
    P = m[prob_cols].to_numpy(float)
    P = np.clip(P, 1e-6, 1)
    P = P / P.sum(axis=1, keepdims=True)
    y = m["obs_class"].to_numpy(int)
    out = {"n_known": int(len(m)), "event_rate": float((y > 0).mean())}
    try:
        out["log_loss"] = float(log_loss(y, P, labels=labels))
    except Exception:
        out["log_loss"] = np.nan
    aucs = []
    for c in range(1, len(prob_cols)):
        try:
            aucs.append(roc_auc_score((y == c).astype(int), P[:, c]))
        except Exception:
            pass
    out["macro_auc"] = float(np.mean(aucs)) if aucs else np.nan
    for c in range(1, len(prob_cols)):
        name = CLASS_NAMES[state][c]
        try:
            out[f"auc_{name}"] = float(roc_auc_score((y == c).astype(int), P[:, c]))
        except Exception:
            out[f"auc_{name}"] = np.nan
    return out


def subgroup_calibration(pred, risk_col, H=180, cause="anypeg"):
    m = pred.copy()
    w_event, _ = ipcw_weights(m[f"u_{cause}"], m[f"d_{cause}"], H)
    m["_y"] = w_event
    m["age_group"] = pd.cut(m["age_at_visit"], [0, 60, 75, 120],
                            labels=["<60", "60-75", ">=75"])
    m["onset_group"] = np.select(
        [m["onset_bulbar"] > 0.5, m["onset_limb"] > 0.5],
        ["bulbar", "limb"], default="other/unknown")
    m["sex_group"] = np.where(m["sex_male"] > 0.5, "male", "female")
    try:
        m["bulbar_group"] = pd.qcut(m["bulbar"], 3, labels=["high function", "mid", "low function"],
                                    duplicates="drop")
    except Exception:
        m["bulbar_group"] = "all"
    rows = []
    for gcol in ["age_group", "onset_group", "sex_group", "bulbar_group"]:
        for g, x in m.groupby(gcol, observed=True):
            kx = x[x["known"]]
            y = kx[f"d_{cause}"].to_numpy(int)
            auc = np.nan
            if len(np.unique(y)) == 2:
                try:
                    auc = float(roc_auc_score(y, kx[risk_col]))
                except Exception:
                    pass
            rows.append({"subgroup": gcol, "level": str(g), "n": len(x),
                         "events": int(y.sum()),
                         "predicted": float(x[risk_col].mean()),
                         "observed": float(x["_y"].mean()),
                         "auc": auc})
    return pd.DataFrame(rows)

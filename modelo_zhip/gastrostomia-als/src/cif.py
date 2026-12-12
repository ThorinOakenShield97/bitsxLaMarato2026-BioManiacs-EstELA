import numpy as np
import pandas as pd

from config import MODEL_FEATURES


def make_grid(lm, months=24):
    d = lm.reset_index(drop=True).copy()
    n = len(d)
    if n == 0:
        return d.assign(_lid=[], _k=[], horizon_month=[])
    d["_lid"] = np.arange(n)
    out = d.loc[d.index.repeat(months)].reset_index(drop=True)
    out["_k"] = np.tile(np.arange(months), n)
    out["horizon_month"] = out["_k"].astype(float)
    out["months_since_peg"] = np.where(
        np.isfinite(out["months_since_peg"]), out["months_since_peg"] + out["_k"], np.nan)
    out["months_since_niv"] = np.where(
        np.isfinite(out["months_since_niv"]), out["months_since_niv"] + out["_k"], np.nan)
    return out


def cif_from_probabilities(P, n_landmarks, months, class_names):
    P = np.asarray(P, dtype=float)
    C = P.shape[1]
    P = P.reshape(n_landmarks, months, C)
    p_event = P[:, :, 1:].sum(axis=2)
    p_none = 1.0 - p_event
    S_before = np.ones_like(p_none)
    if months > 1:
        S_before[:, 1:] = np.cumprod(p_none[:, :-1], axis=1)
    cif = np.cumsum(S_before[:, :, None] * P, axis=1)
    S = np.cumprod(p_none, axis=1)
    out = {}
    for h in [3, 6, 12, 24]:
        if h > months:
            continue
        idx = h - 1
        for c, name in enumerate(class_names[1:], start=1):
            out[f"cif_{name}_{h}m"] = cif[:, idx, c]
        out[f"eventfree_{h}m"] = S[:, idx]
    out["cif_none_6m"] = S[:, 5] if months >= 6 else S[:, -1]
    out["eventfree_6m"] = out.get("eventfree_6m", S[:, -1])
    return pd.DataFrame(out)


def cif_curve_arrays(P, months, class_names):
    P = np.asarray(P, dtype=float)
    C = P.shape[1]
    p_event = P[:, 1:].sum(axis=1)
    p_none = 1.0 - p_event
    S_before = np.concatenate([[1.0], np.cumprod(p_none)[:-1]])
    cif = np.cumsum(S_before[:, None] * P, axis=0)
    S = np.cumprod(p_none)
    df = pd.DataFrame(cif, columns=[f"cif_{n}" for n in class_names])
    df["event_free"] = S
    df["month"] = np.arange(1, len(P) + 1)
    return df


def cif_from_grid(grid, P, class_names, months=24):
    n = int(grid["_lid"].nunique())
    out = cif_from_probabilities(P, n, months, class_names)
    base = (grid.drop_duplicates("_lid", keep="first")
            .sort_values("_lid")
            .reset_index(drop=True))
    base = base[["_lid", "subject_id", "t", "state"]].reset_index(drop=True)
    return pd.concat([base, out.reset_index(drop=True)], axis=1)

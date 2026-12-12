import numpy as np
import pandas as pd

from config import (
    MONTH, MODEL_FEATURES, CLASS_NAMES, LAB_FEATURES, HORIZON_MONTHS, EPS,
    ARTIFACT_DIR,
)


def _baseline_by_group(df, col, group="subject_id"):
    valid = df[col].notna()
    if not valid.any():
        return pd.Series(np.nan, index=df.index, dtype=float)
    cum = valid.astype(int).groupby(df[group]).cumsum()
    first = (df.loc[valid, [group, col]]
             .drop_duplicates(group, keep="first")
             .set_index(group)[col])
    base = df[group].map(first)
    base = base.where(cum >= 1)
    return base.astype(float)


def _slope_per_subject(df, col, window_days, group="subject_id", tcol="t"):
    out = np.full(len(df), np.nan, dtype=float)
    if col not in df.columns:
        return out
    work = df[[group, tcol, col]].copy()
    work["_idx"] = np.arange(len(work))
    for _, g in work.groupby(group, sort=False):
        t = g[tcol].to_numpy(dtype=float)
        v = g[col].to_numpy(dtype=float)
        idx = g["_idx"].to_numpy()
        j = 0
        for i in range(len(g)):
            if not np.isfinite(v[i]):
                continue
            lo = t[i] - window_days
            while j < i and t[j] < lo:
                j += 1
            first = j
            while first < i and not np.isfinite(v[first]):
                first += 1
            if first < i and np.isfinite(v[first]) and (t[i] - t[first]) >= 7.0:
                out[idx[i]] = (v[i] - v[first]) / (t[i] - t[first]) * MONTH
    return out


def build_visits(als, static, events):
    keys = ["subject_id", "t"]
    items = ["Q1_Speech", "Q2_Salivation", "Q3_Swallowing", "Q4_Handwriting",
             "Q5a_Cutting_without_Gastrostomy", "Q5b_Cutting_with_Gastrostomy",
             "Q6_Dressing_and_Hygiene", "Q7_Turning_in_Bed", "Q8_Walking",
             "Q9_Climbing_Stairs", "Q10_Respiratory", "R1_Dyspnea", "R2_Orthopnea",
             "R3_Respiratory_Insufficiency"]
    agg = {c: "min" for c in items}
    agg["has_q5b"] = "max"
    agg["has_q5a"] = "max"
    v = als.groupby(keys, as_index=False).agg(agg)
    v = v.sort_values(keys).reset_index(drop=True)

    q5 = v["Q5a_Cutting_without_Gastrostomy"].where(
        v["Q5a_Cutting_without_Gastrostomy"].notna(), v["Q5b_Cutting_with_Gastrostomy"])
    v["q5"] = q5
    v["bulbar"] = v[["Q1_Speech", "Q2_Salivation", "Q3_Swallowing"]].sum(axis=1, min_count=3)
    v["fine_motor"] = v[["Q4_Handwriting", "q5", "Q6_Dressing_and_Hygiene"]].sum(axis=1, min_count=3)
    v["gross_motor"] = v[["Q7_Turning_in_Bed", "Q8_Walking", "Q9_Climbing_Stairs"]].sum(axis=1, min_count=3)
    v["respiratory_r"] = v[["R1_Dyspnea", "R2_Orthopnea", "R3_Respiratory_Insufficiency"]].sum(axis=1, min_count=3)
    v["alsfrs_r_total"] = v[[
        "Q1_Speech", "Q2_Salivation", "Q3_Swallowing", "Q4_Handwriting", "q5",
        "Q6_Dressing_and_Hygiene", "Q7_Turning_in_Bed", "Q8_Walking",
        "Q9_Climbing_Stairs", "R1_Dyspnea", "R2_Orthopnea", "R3_Respiratory_Insufficiency",
    ]].sum(axis=1, min_count=12)
    v["alsfrs_total10"] = v[[
        "Q1_Speech", "Q2_Salivation", "Q3_Swallowing", "Q4_Handwriting", "q5",
        "Q6_Dressing_and_Hygiene", "Q7_Turning_in_Bed", "Q8_Walking",
        "Q9_Climbing_Stairs", "Q10_Respiratory",
    ]].sum(axis=1, min_count=10)

    v = v.merge(static, left_on="subject_id", right_index=True, how="left")
    v["age_at_visit"] = v["Age"] + (v["t"] - v["Demographics_Delta"].fillna(0.0)) / 365.25
    v["months_since_onset"] = (v["t"] - v["onset_delta"]) / MONTH
    v["months_since_onset"] = v["months_since_onset"].clip(lower=0)
    v["months_since_diagnosis"] = (v["t"] - v["diagnosis_delta"]) / MONTH
    v["months_since_diagnosis"] = v["months_since_diagnosis"].clip(lower=0)
    v["onset_to_diagnosis_months"] = (v["diagnosis_delta"] - v["onset_delta"]) / MONTH
    v["onset_to_diagnosis_months"] = v["onset_to_diagnosis_months"].where(
        v["onset_to_diagnosis_months"] >= 0)
    v["onset_missing_duration"] = v["months_since_onset"].isna().astype(float)
    v["riluzole_use"] = (v["riluzole_start"] <= v["t"]).astype(float)
    v["fhx_als"] = pd.to_numeric(v["fhx_als"], errors="coerce").fillna(0.0).astype(float)

    v = v.sort_values(["subject_id", "t"]).reset_index(drop=True)
    for col in ["alsfrs_r_total", "alsfrs_total10", "bulbar", "respiratory_r"]:
        v[f"{col}_baseline"] = _baseline_by_group(v, col)
    v["bulbar_delta_baseline"] = v["bulbar"] - v["bulbar_baseline"]
    v["respiratory_delta_baseline"] = v["respiratory_r"] - v["respiratory_r_baseline"]
    v["total_delta_baseline"] = v["alsfrs_r_total"] - v["alsfrs_r_total_baseline"]
    v["bulbar_slope_90"] = _slope_per_subject(v, "bulbar", 90)
    v["bulbar_slope_180"] = _slope_per_subject(v, "bulbar", 180)
    v["respiratory_slope_90"] = _slope_per_subject(v, "respiratory_r", 90)
    v["respiratory_slope_180"] = _slope_per_subject(v, "respiratory_r", 180)
    v["total_slope_90"] = _slope_per_subject(v, "alsfrs_r_total", 90)
    v["total_slope_180"] = _slope_per_subject(v, "alsfrs_r_total", 180)
    for col, out in [("bulbar", "bulbar_min"), ("respiratory_r", "respiratory_min"),
                     ("alsfrs_r_total", "total_min")]:
        v[out] = v.groupby("subject_id")[col].cummin()
    v["n_prior_visits"] = v.groupby("subject_id").cumcount().astype(float)
    v["days_since_first_visit"] = v["t"] - v.groupby("subject_id")["t"].transform("min")
    v["days_since_previous_visit"] = v.groupby("subject_id")["t"].diff()

    ev = events[["t_peg", "t_niv", "t_death", "t_lastboth", "t_firstboth"]]
    v = v.merge(ev, left_on="subject_id", right_index=True, how="left")
    v["had_peg"] = (v["t_peg"] <= v["t"]).astype(float)
    v["had_niv"] = (v["t_niv"] <= v["t"]).astype(float)
    v["months_since_peg"] = np.where(v["had_peg"] > 0, (v["t"] - v["t_peg"]) / MONTH, np.nan)
    v["months_since_niv"] = np.where(v["had_niv"] > 0, (v["t"] - v["t_niv"]) / MONTH, np.nan)
    v["state"] = np.select(
        [(v["had_peg"] > 0) & (v["had_niv"] > 0),
         (v["had_peg"] > 0) & (v["had_niv"] <= 0),
         (v["had_peg"] <= 0) & (v["had_niv"] > 0)],
        [3, 1, 2], default=0,
    ).astype(int)
    return v


def _prep_measure(df, value_col, prefix, windows=(90, 180)):
    df = df.copy()
    df["t"] = df["t"].astype(float)
    df["subject_id"] = df["subject_id"].astype(np.int64)
    df = df.sort_values(["subject_id", "t"]).reset_index(drop=True)
    df[f"{prefix}_last"] = df[value_col]
    df[f"{prefix}_baseline"] = _baseline_by_group(df, value_col)
    df[f"{prefix}_min"] = df.groupby("subject_id")[value_col].cummin()
    for w in windows:
        df[f"{prefix}_slope_{w}"] = _slope_per_subject(df, value_col, w)
    return df


def _merge_last(v, m, cols, suffix_t="_t_measure"):
    left = v.sort_values("t").copy()
    left["t"] = left["t"].astype(float)
    left["subject_id"] = left["subject_id"].astype(np.int64)
    right = m.sort_values("t").copy()
    right["t"] = right["t"].astype(float)
    right["subject_id"] = right["subject_id"].astype(np.int64)
    right = right.rename(columns={"t": suffix_t})
    out = pd.merge_asof(
        left, right, left_on="t", right_on=suffix_t, by="subject_id",
        direction="backward", allow_exact_matches=True,
    )
    out = out.sort_values(["subject_id", "t"]).reset_index(drop=True)
    return out


def add_measurement_features(v, measures):
    vent = measures["vent"].copy()
    vent = _prep_measure(vent, "pct", "vent_pct", windows=(90, 180))
    vent["vent_pct_change"] = vent["vent_pct_last"] - vent["vent_pct_baseline"]
    vent["_ever_fvc"] = vent["has_fvc"].groupby(vent["subject_id"]).cummax()
    vent["_ever_svc"] = vent["has_svc"].groupby(vent["subject_id"]).cummax()
    keep = ["subject_id", "t", "vent_pct_last", "vent_pct_min", "vent_pct_baseline",
            "vent_pct_change", "vent_pct_slope_90", "vent_pct_slope_180",
            "_ever_fvc", "_ever_svc"]
    v = _merge_last(v, vent[keep], keep)
    v["vent_days_since"] = v["t"] - v["_t_measure"]
    v["has_fvc"] = v["_ever_fvc"].fillna(0.0)
    v["has_svc"] = v["_ever_svc"].fillna(0.0)
    v = v.drop(columns=["_t_measure", "_ever_fvc", "_ever_svc"])

    vit = measures["vitals"].copy()
    vit = _prep_measure(vit[["subject_id", "t", "weight_kg"]], "weight_kg", "weight_kg", windows=(90, 180))
    vit["weight_change_pct_baseline"] = (
        (vit["weight_kg_last"] - vit["weight_kg_baseline"]) / vit["weight_kg_baseline"] * 100.0)
    vit = vit.rename(columns={"weight_kg_min": "weight_min",
                              "weight_kg_slope_90": "weight_slope_90",
                              "weight_kg_slope_180": "weight_slope_180"})
    keepw = ["subject_id", "t", "weight_kg_last", "weight_min", "weight_kg_baseline",
             "weight_change_pct_baseline", "weight_slope_90", "weight_slope_180"]
    v = _merge_last(v, vit[keepw], keepw)
    v["weight_days_since"] = v["t"] - v["_t_measure"]
    v = v.drop(columns=["_t_measure"])

    bmi = measures["vitals"][["subject_id", "t", "bmi", "pulse", "resp_rate"]].copy()
    bmi = bmi.sort_values(["subject_id", "t"])
    v = _merge_last(v, bmi, ["subject_id", "t", "bmi", "pulse", "resp_rate"])
    v = v.rename(columns={"bmi": "bmi_last", "pulse": "pulse_last", "resp_rate": "resp_rate_last"})
    v = v.drop(columns=["_t_measure"], errors="ignore")

    nfl = measures["nfl"].copy()
    nfl = _prep_measure(nfl, "nfl_log10", "nfl_log10", windows=(180,))
    keepn = ["subject_id", "t", "nfl_log10_last", "nfl_log10_slope_180"]
    v = _merge_last(v, nfl[keepn], keepn)
    v["nfl_days_since"] = v["t"] - v["_t_measure"]
    v["nfl_available"] = v["nfl_log10_last"].notna().astype(float)
    v = v.drop(columns=["_t_measure"])

    grip = measures["grip"].copy()
    grip = _prep_measure(grip[["subject_id", "t", "grip_kg"]], "grip_kg", "grip_kg", windows=(180,))
    keepg = ["subject_id", "t", "grip_kg_last", "grip_kg_min", "grip_kg_slope_180"]
    v = _merge_last(v, grip[keepg], keepg)
    v["grip_days_since"] = v["t"] - v["_t_measure"]
    v = v.drop(columns=["_t_measure"])

    labs = measures["labs"]
    for lab in ["albumin", "creatinine", "ck", "hemoglobin", "chloride", "bicarbonate", "sodium", "glucose"]:
        l = labs[labs["lab"] == lab][["subject_id", "t", "val"]].copy()
        if l.empty:
            v[f"lab_{lab}_last"] = np.nan
            v[f"lab_{lab}_slope_180"] = np.nan
            v[f"lab_{lab}_missing"] = 1.0
            continue
        l = _prep_measure(l, "val", f"lab_{lab}", windows=(180,))
        keep = ["subject_id", "t", f"lab_{lab}_last", f"lab_{lab}_slope_180"]
        v = _merge_last(v, l[keep], keep)
        v[f"lab_{lab}_missing"] = v[f"lab_{lab}_last"].isna().astype(float)
        v = v.drop(columns=["_t_measure"])

    for c in MODEL_FEATURES:
        if c not in v.columns:
            v[c] = np.nan
    return v


def build_landmarks(visits):
    lm = visits.dropna(subset=["Q3_Swallowing", "R3_Respiratory_Insufficiency"]).copy()
    lm = lm[lm["t"] <= lm["t_lastboth"]]
    lm = lm[~(lm["t_death"] <= lm["t"])]
    lm = lm.sort_values(["subject_id", "t"]).reset_index(drop=True)
    lm["t_censor"] = np.where(np.isfinite(lm["t_death"]),
                              np.maximum(lm["t_lastboth"], lm["t_death"]),
                              lm["t_lastboth"])
    return lm


def _first_event(row):
    t = row["t"]
    state = row["state"]
    cand = []
    if state == 0:
        if row["t_peg"] > t:
            cand.append((row["t_peg"], "peg"))
        if row["t_niv"] > t:
            cand.append((row["t_niv"], "niv"))
        if row["t_death"] > t:
            cand.append((row["t_death"], "death"))
        if row["t_peg"] > t and row["t_niv"] > t and abs(row["t_peg"] - row["t_niv"]) < EPS:
            return row["t_peg"], "both"
    elif state == 1:
        if row["t_niv"] > t:
            cand.append((row["t_niv"], "niv"))
        if row["t_death"] > t:
            cand.append((row["t_death"], "death"))
    elif state == 2:
        if row["t_peg"] > t:
            cand.append((row["t_peg"], "peg"))
        if row["t_death"] > t:
            cand.append((row["t_death"], "death"))
    else:
        if row["t_death"] > t:
            cand.append((row["t_death"], "death"))
    if not cand:
        return np.inf, None
    cand.sort(key=lambda x: x[0])
    return cand[0]


def expand_landmarks(lm, state, horizon_months=HORIZON_MONTHS):
    d = lm[lm["state"] == state].copy().reset_index(drop=True)
    if d.empty:
        return d
    first = d.apply(_first_event, axis=1)
    d["_event_t"] = [x[0] for x in first]
    d["_event_type"] = [x[1] for x in first]
    d["_end"] = np.minimum(d["_event_t"], d["t_censor"])
    d = d[np.isfinite(d["_end"]) & (d["_end"] > d["t"])].copy()
    if d.empty:
        return d
    d["max_k"] = np.floor((d["_end"] - d["t"] - EPS) / MONTH).astype(int)
    d["max_k"] = np.minimum(d["max_k"], horizon_months - 1)
    d = d[d["max_k"] >= 0].reset_index(drop=True)
    if d.empty:
        return d
    ek = np.full(len(d), -1, dtype=int)
    fin = np.isfinite(d["_event_t"].to_numpy())
    if fin.any():
        ek[fin] = np.floor((d["_event_t"].to_numpy()[fin] - d["t"].to_numpy()[fin] - EPS) / MONTH).astype(int)
    valid_event = (d["_event_type"].notna().to_numpy() & np.isfinite(d["_event_t"].to_numpy())
                   & (d["_event_t"].to_numpy() <= d["t_censor"].to_numpy() + EPS)
                   & (ek <= d["max_k"].to_numpy()))
    d["_event_k"] = np.where(valid_event, ek, -1)
    d["_event_type"] = np.where(valid_event, d["_event_type"], None)

    keep = list(dict.fromkeys(MODEL_FEATURES + [
        "subject_id", "t", "state", "t_censor", "max_k", "_event_t", "_event_type", "_event_k"]))
    d = d[keep]
    counts = (d["max_k"] + 1).to_numpy()
    total = int(counts.sum())
    pos = np.arange(total)
    starts = np.repeat(np.cumsum(counts) - counts, counts)
    idx = np.repeat(np.arange(len(d)), counts)
    out = d.iloc[idx].reset_index(drop=True)
    out["horizon_month"] = (pos - starts).astype(float)
    out["months_since_peg"] = np.where(
        np.isfinite(out["months_since_peg"]), out["months_since_peg"] + out["horizon_month"], np.nan)
    out["months_since_niv"] = np.where(
        np.isfinite(out["months_since_niv"]), out["months_since_niv"] + out["horizon_month"], np.nan)
    out["class_name"] = "none"
    ev_mask = (out["_event_k"] >= 0) & (out["horizon_month"] == out["_event_k"].astype(float))
    out.loc[ev_mask, "class_name"] = out.loc[ev_mask, "_event_type"].astype(str)
    names = CLASS_NAMES[state]
    out["class_idx"] = out["class_name"].map({n: i for i, n in enumerate(names)}).astype(int)
    return out


def build_datasets(visits, lm):
    frames = {}
    for s in [0, 1, 2, 3]:
        frames[s] = expand_landmarks(lm, s)
    return frames

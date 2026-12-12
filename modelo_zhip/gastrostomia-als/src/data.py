import numpy as np
import pandas as pd

from config import DATA_DIR, MONTH, LAB_TESTS


def _read(name, **kwargs):
    return pd.read_csv(DATA_DIR / name, low_memory=False, **kwargs)


def load_alsfrs():
    cols = [
        "subject_id", "Q1_Speech", "Q2_Salivation", "Q3_Swallowing", "Q4_Handwriting",
        "Q5a_Cutting_without_Gastrostomy", "Q5b_Cutting_with_Gastrostomy",
        "Q6_Dressing_and_Hygiene", "Q7_Turning_in_Bed", "Q8_Walking", "Q9_Climbing_Stairs",
        "Q10_Respiratory", "ALSFRS_Delta", "ALSFRS_Total", "ALSFRS_R_Total",
        "R_1_Dyspnea", "R_2_Orthopnea", "R_3_Respiratory_Insufficiency",
    ]
    df = _read("F_PROACT_ALSFRS.csv", usecols=cols)
    num = [c for c in cols if c not in ("subject_id",)]
    for c in num:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.rename(columns={
        "R_1_Dyspnea": "R1_Dyspnea",
        "R_2_Orthopnea": "R2_Orthopnea",
        "R_3_Respiratory_Insufficiency": "R3_Respiratory_Insufficiency",
    })
    df = df.dropna(subset=["subject_id", "ALSFRS_Delta"]).copy()
    df["subject_id"] = df["subject_id"].astype(np.int64)
    df["t"] = df["ALSFRS_Delta"].astype(float)
    df["has_q5b"] = df["Q5b_Cutting_with_Gastrostomy"].notna()
    df["has_q5a"] = df["Q5a_Cutting_without_Gastrostomy"].notna()
    df = df.sort_values(["subject_id", "t"]).reset_index(drop=True)
    return df


def load_death():
    df = _read("F_PROACT_DEATHDATA.csv")
    df["subject_id"] = pd.to_numeric(df["subject_id"], errors="coerce")
    df = df.dropna(subset=["subject_id"]).copy()
    df["subject_id"] = df["subject_id"].astype(np.int64)
    df["Death_Days"] = pd.to_numeric(df["Death_Days"], errors="coerce")
    df["died"] = df["Subject_Died"].astype(str).str.strip().str.lower().eq("yes")
    g = df.groupby("subject_id", as_index=True).agg(
        died=("died", "max"),
        death_days=("Death_Days", "min"),
    )
    return g


def load_static():
    dem = _read("F_PROACT_DEMOGRAPHICS.csv", usecols=[
        "subject_id", "Demographics_Delta", "Age", "Ethnicity", "Race_Caucasian", "Sex",
    ])
    dem["subject_id"] = pd.to_numeric(dem["subject_id"], errors="coerce")
    dem = dem.dropna(subset=["subject_id"]).copy()
    dem["subject_id"] = dem["subject_id"].astype(np.int64)
    dem["Age"] = pd.to_numeric(dem["Age"], errors="coerce")
    dem["Demographics_Delta"] = pd.to_numeric(dem["Demographics_Delta"], errors="coerce").fillna(0.0)
    dem["Race_Caucasian"] = pd.to_numeric(dem["Race_Caucasian"], errors="coerce")
    dem["sex_male"] = np.where(
        dem["Sex"].astype(str).str.strip().str.lower().eq("male"), 1.0,
        np.where(dem["Sex"].astype(str).str.strip().str.lower().eq("female"), 0.0, np.nan),
    )
    dem = dem.sort_values(["subject_id"]).drop_duplicates("subject_id", keep="last")
    dem = dem.set_index("subject_id")
    dem["race_caucasian"] = dem["Race_Caucasian"].fillna(0.0).clip(0, 1)
    dem["race_missing"] = dem["Race_Caucasian"].isna().astype(float)
    dem["age_missing"] = dem["Age"].isna().astype(float)

    hist = _read("F_PROACT_ALSHISTORY.csv", usecols=[
        "subject_id", "Site_of_Onset___Bulbar", "Site_of_Onset___Limb",
        "Site_of_Onset___Limb_and_Bulbar", "Site_of_Onset___Other", "Site_of_Onset___Spine",
        "Site_of_Onset", "Onset_Delta", "Diagnosis_Delta",
    ])
    hist["subject_id"] = pd.to_numeric(hist["subject_id"], errors="coerce")
    hist = hist.dropna(subset=["subject_id"]).copy()
    hist["subject_id"] = hist["subject_id"].astype(np.int64)
    for c in ["Site_of_Onset___Bulbar", "Site_of_Onset___Limb", "Site_of_Onset___Limb_and_Bulbar",
              "Site_of_Onset___Other", "Site_of_Onset___Spine", "Onset_Delta", "Diagnosis_Delta"]:
        hist[c] = pd.to_numeric(hist[c], errors="coerce")
    txt = hist["Site_of_Onset"].astype(str).str.lower()
    hist["_bulbar"] = np.fmax(
        hist["Site_of_Onset___Bulbar"].fillna(0),
        np.where(hist["Site_of_Onset___Limb_and_Bulbar"].fillna(0).gt(0), 1, 0),
    )
    hist["_bulbar"] = np.fmax(hist["_bulbar"], txt.str.contains("bulbar", na=False).astype(int))
    hist["_limb"] = np.fmax(
        hist["Site_of_Onset___Limb"].fillna(0),
        np.fmax(hist["Site_of_Onset___Spine"].fillna(0),
                np.where(hist["Site_of_Onset___Limb_and_Bulbar"].fillna(0).gt(0), 1, 0)),
    )
    hist["_limb"] = np.fmax(hist["_limb"], txt.str.contains("limb|spinal", na=False).astype(int))
    hist["_other"] = np.fmax(hist["Site_of_Onset___Other"].fillna(0),
                             txt.str.contains("other", na=False).astype(int))
    hist["_known"] = ((hist[["_bulbar", "_limb", "_other"]].fillna(0).sum(axis=1) > 0)
                      | hist["Site_of_Onset"].notna())
    hg = hist.groupby("subject_id").agg(
        onset_bulbar=("_bulbar", "max"),
        onset_limb=("_limb", "max"),
        onset_other=("_other", "max"),
        onset_known=("_known", "max"),
        onset_delta=("Onset_Delta", "min"),
        diagnosis_delta=("Diagnosis_Delta", "min"),
    )
    hg["onset_missing"] = (~hg["onset_known"].astype(bool)).astype(float)
    hg["onset_bulbar"] = hg["onset_bulbar"].fillna(0).clip(0, 1)
    hg["onset_limb"] = hg["onset_limb"].fillna(0).clip(0, 1)
    hg["onset_other"] = hg["onset_other"].fillna(0).clip(0, 1)

    el = _read("F_PROACT_ELESCORIAL.csv")
    el["subject_id"] = pd.to_numeric(el["subject_id"], errors="coerce")
    el = el.dropna(subset=["subject_id"]).copy()
    el["subject_id"] = el["subject_id"].astype(np.int64)
    el["delta_days"] = pd.to_numeric(el["delta_days"], errors="coerce").fillna(0.0)
    mapping = {
        "Definite": 4.0,
        "Probable": 3.0,
        "Probable Laboratory Supported": 2.0,
        "Probable LaboratorySupported": 2.0,
        "Possible": 1.0,
        "Suspected": 0.0,
    }
    el["el_escorial_ord"] = el["el_escorial"].map(mapping)
    el = el.dropna(subset=["el_escorial_ord"]).sort_values(["subject_id", "delta_days"])
    el = el.drop_duplicates("subject_id", keep="last").set_index("subject_id")

    ril = _read("F_PROACT_RILUZOLE.csv", usecols=["subject_id", "Subject_used_Riluzole", "Riluzole_use_Delta"])
    ril["subject_id"] = pd.to_numeric(ril["subject_id"], errors="coerce")
    ril = ril.dropna(subset=["subject_id"]).copy()
    ril["subject_id"] = ril["subject_id"].astype(np.int64)
    ril["Riluzole_use_Delta"] = pd.to_numeric(ril["Riluzole_use_Delta"], errors="coerce")
    ril["yes"] = ril["Subject_used_Riluzole"].astype(str).str.strip().str.lower().eq("yes")
    ril = ril.sort_values(["subject_id", "Riluzole_use_Delta"])
    rg = ril.groupby("subject_id").agg(any_yes=("yes", "max"))
    rstart = ril.loc[ril["yes"]].groupby("subject_id")["Riluzole_use_Delta"].min()
    rg["riluzole_start"] = rstart
    rg.loc[rg["any_yes"] & rg["riluzole_start"].isna(), "riluzole_start"] = 0.0
    rg["riluzole_start"] = rg["riluzole_start"].fillna(np.inf)

    fh = _read("F_PROACT_FAMILYHISTORY.csv")
    fh["subject_id"] = pd.to_numeric(fh["subject_id"], errors="coerce")
    fh = fh.dropna(subset=["subject_id"]).copy()
    fh["subject_id"] = fh["subject_id"].astype(np.int64)
    rel_cols = ["Aunt", "Aunt__Maternal_", "Aunt__Paternal_", "Cousin", "Cousin__Paternal_",
                "Cousin__Maternal_", "Father", "Grandfather", "Grandfather__Maternal_",
                "Grandfather__Paternal_", "Grandmother", "Grandmother__Maternal_",
                "Grandmother__Paternal_", "Mother", "Nephew", "Nephew__Maternal_",
                "Nephew__Paternal_", "Niece", "Niece__Maternal_", "Niece__Paternal_",
                "Other", "Sibling", "Uncle", "Uncle__Maternal_", "Uncle__Paternal_",
                "Son", "Daughter", "Sister", "Brother", "Volunteer"]
    rel = [c for c in rel_cols if c in fh.columns]
    for c in rel:
        fh[c] = pd.to_numeric(fh[c], errors="coerce")
    fh["_rel"] = (fh[rel].fillna(0) > 0).any(axis=1)
    fh["_neuro"] = fh["Family_Hx_of_Neuro_Disease"].astype(str).str.strip().str.lower().eq("als")
    fhg = fh.groupby("subject_id").agg(fhx_als=("_rel", "max"), fhx_neuro=("_neuro", "max"))
    fhg["fhx_als"] = np.fmax(fhg["fhx_als"].fillna(0), fhg["fhx_neuro"].fillna(0)).clip(0, 1)

    static = dem[["Age", "Demographics_Delta", "sex_male", "race_caucasian", "race_missing", "age_missing"]].join(
        hg, how="left").join(el[["el_escorial_ord"]], how="left").join(rg[["riluzole_start"]], how="left").join(
        fhg[["fhx_als"]], how="left")
    static["el_escorial_missing"] = static["el_escorial_ord"].isna().astype(float)
    static["fhx_als"] = static["fhx_als"].fillna(0.0)
    static["onset_bulbar"] = static["onset_bulbar"].fillna(0.0)
    static["onset_limb"] = static["onset_limb"].fillna(0.0)
    static["onset_other"] = static["onset_other"].fillna(0.0)
    static["onset_missing"] = static["onset_missing"].fillna(1.0)
    static["riluzole_start"] = static["riluzole_start"].fillna(np.inf)
    static.index.name = "subject_id"
    return static


def derive_events(als, death):
    rows = []
    for sid, g in als.groupby("subject_id", sort=False):
        t = g["t"].to_numpy()
        q3 = g["Q3_Swallowing"].to_numpy()
        q5b = g["has_q5b"].to_numpy()
        r3 = g["R3_Respiratory_Insufficiency"].to_numpy()
        q3n = np.isfinite(q3)
        r3n = np.isfinite(r3)
        peg_mask = (q3n & (q3 <= 1.0)) | q5b
        niv_mask = r3n & (r3 <= 3.0)
        t_peg = float(np.min(t[peg_mask])) if peg_mask.any() else np.inf
        t_niv = float(np.min(t[niv_mask])) if niv_mask.any() else np.inf
        joint = q3n & r3n
        t_lastboth = float(np.max(t[joint])) if joint.any() else np.nan
        t_firstboth = float(np.min(t[joint])) if joint.any() else np.nan
        rows.append({
            "subject_id": sid,
            "t_peg": t_peg,
            "t_niv": t_niv,
            "t_lastboth": t_lastboth,
            "t_firstboth": t_firstboth,
            "t_first": float(np.min(t)),
            "t_last": float(np.max(t)),
            "n_visits": int(len(g)),
            "n_joint": int(joint.sum()),
        })
    ev = pd.DataFrame(rows).set_index("subject_id")
    ev = ev.join(death, how="left")
    ev["t_death"] = np.where(ev["died"].fillna(False) & ev["death_days"].notna(),
                             ev["death_days"], np.inf)
    ev["died"] = ev["died"].fillna(False)
    ev = ev[ev["n_joint"] > 0].copy()
    return ev


def load_fvc_svc():
    fvc = _read("F_PROACT_FVC.csv", usecols=[
        "subject_id", "Subject_Liters_Trial_1", "pct_of_Normal_Trial_1",
        "Subject_Liters_Trial_2", "pct_of_Normal_Trial_2",
        "Subject_Liters_Trial_3", "pct_of_Normal_Trial_3",
        "Forced_Vital_Capacity_Delta",
    ])
    svc = _read("F_PROACT_SVC.csv", usecols=[
        "subject_id", "Subject_Liters_Trial_1", "pct_of_Normal_Trial_1",
        "Subject_Liters__Trial_2_", "pct_of_Normal_Trial_2",
        "Subject_Liters__Trial_3_", "pct_of_Normal_Trial_3",
        "Slow_vital_Capacity_Delta",
    ])
    out = []
    for df, src, tcol, lcols, pcols in [
        (fvc, "fvc", "Forced_Vital_Capacity_Delta",
         ["Subject_Liters_Trial_1", "Subject_Liters_Trial_2", "Subject_Liters_Trial_3"],
         ["pct_of_Normal_Trial_1", "pct_of_Normal_Trial_2", "pct_of_Normal_Trial_3"]),
        (svc, "svc", "Slow_vital_Capacity_Delta",
         ["Subject_Liters_Trial_1", "Subject_Liters__Trial_2_", "Subject_Liters__Trial_3_"],
         ["pct_of_Normal_Trial_1", "pct_of_Normal_Trial_2", "pct_of_Normal_Trial_3"]),
    ]:
        df["subject_id"] = pd.to_numeric(df["subject_id"], errors="coerce")
        df = df.dropna(subset=["subject_id"]).copy()
        df["subject_id"] = df["subject_id"].astype(np.int64)
        df["t"] = pd.to_numeric(df[tcol], errors="coerce")
        for c in lcols + pcols:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        pct = df[pcols].where((df[pcols] >= 5) & (df[pcols] <= 150))
        lit = df[lcols].where((df[lcols] >= 0.2) & (df[lcols] <= 10))
        out.append(pd.DataFrame({
            "subject_id": df["subject_id"],
            "t": df["t"],
            "pct": pct.max(axis=1),
            "liters": lit.max(axis=1),
            "source": src,
        }))
    vent = pd.concat(out, ignore_index=True)
    vent = vent.dropna(subset=["t"])
    vent = vent.sort_values(["subject_id", "t"])
    vent = vent.groupby(["subject_id", "t", "source"], as_index=False).agg(
        pct=("pct", "max"), liters=("liters", "max"))
    vent = vent.sort_values(["subject_id", "t", "source"])
    vent["src_rank"] = np.where(vent["source"].eq("fvc"), 0, 1)
    vent = vent.sort_values(["subject_id", "t", "src_rank"]).drop_duplicates(
        ["subject_id", "t"], keep="first").drop(columns=["src_rank"])
    vent["has_fvc"] = vent["source"].eq("fvc").astype(float)
    vent["has_svc"] = vent["source"].eq("svc").astype(float)
    return vent


def load_vitals():
    vs = _read("F_PROACT_VITALSIGNS.csv", usecols=[
        "subject_id", "Weight", "Weight_Units", "Height", "Height_Units",
        "Vital_Signs_Delta", "Pulse", "Respiratory_Rate",
    ])
    vs["subject_id"] = pd.to_numeric(vs["subject_id"], errors="coerce")
    vs = vs.dropna(subset=["subject_id"]).copy()
    vs["subject_id"] = vs["subject_id"].astype(np.int64)
    vs["t"] = pd.to_numeric(vs["Vital_Signs_Delta"], errors="coerce")
    for c in ["Weight", "Height", "Pulse", "Respiratory_Rate"]:
        vs[c] = pd.to_numeric(vs[c], errors="coerce")
    unit = vs["Weight_Units"].astype(str).str.strip().str.lower()
    wt = vs["Weight"].astype(float)
    lb = unit.isin(["pounds", "lb", "lbs"])
    kg = unit.isin(["kilograms", "kg"])
    wt = np.where(lb, wt * 0.45359237, wt)
    wt = np.where((~lb) & (~kg) & (wt > 250), wt * 0.45359237, wt)
    wt = np.where((wt >= 20) & (wt <= 300), wt, np.nan)
    hs = vs["Height_Units"].astype(str).str.strip().str.lower()
    ht = vs["Height"].astype(float)
    inch = hs.isin(["inches", "in"])
    ht = np.where(inch, ht * 2.54, ht)
    ht = np.where((~inch) & (ht > 0) & (ht < 3), ht * 100.0, ht)
    ht = np.where((~inch) & (ht > 0) & (ht < 100), ht, ht)
    ht = np.where((ht >= 120) & (ht <= 230), ht, np.nan)
    vs["weight_kg"] = wt
    vs["height_cm"] = ht
    vs["bmi"] = vs["weight_kg"] / (vs["height_cm"] / 100.0) ** 2
    vs["bmi"] = vs["bmi"].where(vs["bmi"].between(10, 70))
    vs = vs.dropna(subset=["t"])
    vs = vs.sort_values(["subject_id", "t"])
    w = vs.dropna(subset=["weight_kg"]).copy()
    w = w.groupby(["subject_id", "t"], as_index=False).agg(
        weight_kg=("weight_kg", "mean"), bmi=("bmi", "mean"))
    vit = vs.groupby(["subject_id", "t"], as_index=False).agg(
        pulse=("Pulse", "mean"), resp_rate=("Respiratory_Rate", "mean"))
    w = w.merge(vit, on=["subject_id", "t"], how="outer")
    w = w.sort_values(["subject_id", "t"]).reset_index(drop=True)
    return w


def load_nfl():
    nf = _read("F_PROACT_NEUROFILAMENT.csv", usecols=[
        "subject_id", "Collection_Delta", "Result", "Matrix",
    ])
    nf["subject_id"] = pd.to_numeric(nf["subject_id"], errors="coerce")
    nf = nf.dropna(subset=["subject_id"]).copy()
    nf["subject_id"] = nf["subject_id"].astype(np.int64)
    nf["t"] = pd.to_numeric(nf["Collection_Delta"], errors="coerce")
    nf["result"] = pd.to_numeric(nf["Result"], errors="coerce")
    nf = nf.dropna(subset=["t", "result"])
    nf = nf[nf["result"] > 0]
    nf["nfl_log10"] = np.log10(nf["result"])
    nf = nf.groupby(["subject_id", "t"], as_index=False).agg(nfl_log10=("nfl_log10", "mean"))
    return nf.sort_values(["subject_id", "t"]).reset_index(drop=True)


def load_grip():
    hg = _read("F_PROACT_HANDGRIPSTRENGTH.csv", usecols=[
        "subject_id", "Test_Result", "MS_Delta", "Test_Unit", "Test_Laterality",
    ])
    hg["subject_id"] = pd.to_numeric(hg["subject_id"], errors="coerce")
    hg = hg.dropna(subset=["subject_id"]).copy()
    hg["subject_id"] = hg["subject_id"].astype(np.int64)
    hg["t"] = pd.to_numeric(hg["MS_Delta"], errors="coerce")
    hg["val"] = pd.to_numeric(hg["Test_Result"], errors="coerce")
    unit = hg["Test_Unit"].astype(str).str.strip().str.lower()
    hg["grip_kg"] = np.where(unit.isin(["pounds", "lb", "lbs"]), hg["val"] * 0.45359237, hg["val"])
    hg["grip_kg"] = hg["grip_kg"].where(hg["grip_kg"].between(0, 120))
    hg = hg.dropna(subset=["t", "grip_kg"])
    hg = hg.groupby(["subject_id", "t"], as_index=False).agg(
        grip_kg=("grip_kg", "mean"), grip_max=("grip_kg", "max"))
    return hg.sort_values(["subject_id", "t"]).reset_index(drop=True)


def load_labs():
    pieces = []
    usecols = ["subject_id", "Test_Name", "Test_Result", "Test_Unit", "Laboratory_Delta"]
    for chunk in pd.read_csv(DATA_DIR / "F_PROACT_LABS.csv", usecols=usecols, chunksize=250000, low_memory=False):
        chunk = chunk[chunk["Test_Name"].isin(LAB_TESTS.keys())]
        if chunk.empty:
            continue
        chunk["subject_id"] = pd.to_numeric(chunk["subject_id"], errors="coerce")
        chunk = chunk.dropna(subset=["subject_id"]).copy()
        chunk["subject_id"] = chunk["subject_id"].astype(np.int64)
        chunk["t"] = pd.to_numeric(chunk["Laboratory_Delta"], errors="coerce")
        chunk["val"] = pd.to_numeric(chunk["Test_Result"], errors="coerce")
        chunk["lab"] = chunk["Test_Name"].map(LAB_TESTS)
        unit = chunk["Test_Unit"].astype(str).str.strip().str.lower()
        v = chunk["val"].astype(float)
        lab = chunk["lab"]
        v = np.where(lab.eq("albumin") & unit.isin(["g/dl", "gm/dl", "g/dl"]), v * 10.0, v)
        v = np.where(lab.eq("hemoglobin") & unit.isin(["g/dl", "gm/dl"]), v * 10.0, v)
        v = np.where(lab.eq("creatinine") & unit.isin(["mg/dl"]), v * 88.4, v)
        v = np.where(lab.eq("glucose") & unit.isin(["mg/dl"]), v / 18.0, v)
        limits = {
            "albumin": (10, 60), "creatinine": (20, 1200), "ck": (5, 20000),
            "hemoglobin": (50, 220), "chloride": (70, 140), "bicarbonate": (5, 50),
            "sodium": (100, 190), "glucose": (1, 50),
        }
        lo = chunk["lab"].map({k: x[0] for k, x in limits.items()})
        hi = chunk["lab"].map({k: x[1] for k, x in limits.items()})
        chunk["val"] = pd.Series(v, index=chunk.index).where(
            pd.Series(v, index=chunk.index).between(lo, hi))
        chunk = chunk.dropna(subset=["t", "val"])
        pieces.append(chunk[["subject_id", "t", "lab", "val"]])
    labs = pd.concat(pieces, ignore_index=True)
    labs = labs.groupby(["subject_id", "t", "lab"], as_index=False).agg(val=("val", "mean"))
    labs = labs.sort_values(["subject_id", "lab", "t"]).reset_index(drop=True)
    return labs


def load_all_measurements():
    return {
        "vent": load_fvc_svc(),
        "vitals": load_vitals(),
        "nfl": load_nfl(),
        "grip": load_grip(),
        "labs": load_labs(),
    }

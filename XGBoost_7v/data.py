"""Cohorte, partición por persona y variables disponibles en la visita."""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

MONTH = 30.44
SEED = 2026
DATA = None

def read(name):
    return pd.read_csv(DATA / f"F_PROACT_{name}.csv", low_memory=False).rename(columns={"subject_id":"id"})

def cohort():
    a = read("ALSFRS").dropna(subset=["ALSFRS_Delta"]).rename(columns={"ALSFRS_Delta":"day"})
    r = ["R_1_Dyspnea","R_2_Orthopnea","R_3_Respiratory_Insufficiency"]
    a[r] = a[r].apply(pd.to_numeric,errors="coerce")
    a["g"] = (a.Q3_Swallowing<=1) | a.Q5b_Cutting_with_Gastrostomy.notna()
    a["v"] = a[r[2]]<=3
    a["rev"] = a[r].notna().any(axis=1)
    a["bulbar"] = a[["Q1_Speech","Q2_Salivation","Q3_Swallowing"]].sum(axis=1,min_count=3)
    a["respiratoria"] = a[r[:2]].sum(axis=1,min_count=2)
    a["motora"] = a.filter(regex="^Q[46789]_").sum(axis=1,min_count=5)
    w = a.groupby(["id","day"],as_index=False).agg(
        g=("g","max"),v=("v","max"),rev=("rev","max"),bulbar=("bulbar","mean"),
        respiratoria=("respiratoria","mean"),motora=("motora","mean"))
    e = w.groupby("id").agg(first=("day","min"),last=("day","max"),rev=("rev","max"))
    for col in ["g","v"]:
        e[col] = w[w[col]].groupby("id").day.min()
    d = read("DEATHDATA")
    e["death"] = d[d.Subject_Died.str.lower()=="yes"].groupby("id").Death_Days.min()
    e = e[e.rev & (e["first"]<e["last"]) & e.g.ne(e["first"]) & e.v.ne(e["first"])].copy()
    assert not (e.death<e["last"]).any()
    e["death"] = e.death.where(e.death<=e["last"]+MONTH)
    e["event"] = np.select([e.g==e.v,e.g.notna() & (e.v.isna() | (e.g<e.v)),e.v.notna(),e.death.notna()],[3,1,2,4],0)
    assert e.event.value_counts().sort_index().tolist()==[3129,589,1132,157,145]
    train,test = train_test_split(e.index, test_size=1717, stratify=e.event, random_state=SEED)
    assert not train.intersection(test).size and len(train)+len(test)==len(e)
    e["grupo"] = np.where(e.index.isin(train),"train","test")
    return w.drop(columns=["g","v","rev"]),e

def fingerprint(e):
    return hashlib.sha256(e[["grupo","event"]].sort_index().to_csv().encode()).hexdigest()

def recent(w, data, cols, days):
    data = data.dropna(subset=["day",cols[0]]).groupby(["id","day"],as_index=False)[cols].mean()
    return pd.merge_asof(w.sort_values("day"),data.sort_values("day"),on="day",by="id",
                         tolerance=float(days),direction="backward").sort_values(["id","day"]).reset_index(drop=True)

def build(w,e):
    # e contiene únicamente las personas del conjunto solicitado.
    w = w.merge(e.reset_index(),on="id",validate="many_to_one")
    w["time"] = w[["g","v","death"]].min(axis=1).fillna(w["last"])-w.day
    w = w[w.time>0].copy()
    w["y"] = w.event
    demo = read("DEMOGRAPHICS").set_index("id")
    w["edad"] = w.id.map(demo.Age)
    date = w.id.map(demo.Demographics_Delta)
    w.loc[date>w.day,"edad"] = np.nan
    h = read("ALSHISTORY")
    h["day"] = h.Subject_ALS_History_Delta
    h["onset"] = h.Onset_Delta.where(h.Onset_Delta.between(-3650,0))
    w = recent(w,h,["onset"],5000)
    w["meses_inicio"] = ((w.day-w.onset)/MONTH).where(w.onset<=w.day)
    for name,delta in [("FVC","Forced_Vital_Capacity_Delta"),("SVC","Slow_vital_Capacity_Delta")]:
        z = read(name).rename(columns={delta:"day"})
        z[name] = z.filter(regex="^pct_of_Normal").apply(lambda c:c.where(c.between(10,200))).max(axis=1)
        w = recent(w,z,[name],90)
    w["vc"] = w.FVC.fillna(w.SVC)
    z = read("VITALSIGNS").rename(columns={"Vital_Signs_Delta":"day"})
    kg = z.Weight*z.Weight_Units.map({"kg":1,"Kilograms":1,"Pounds":.453592})
    z["kg"] = kg.where(kg.between(20,300))
    w = recent(w,z,["kg"],60)
    baseline = z.dropna(subset=["day","kg"]).sort_values("day").groupby("id").kg.first()
    w["cambio_peso"] = (100*(w.kg/w.id.map(baseline)-1)).where(lambda x:x.abs()<=30)
    return w

def prepare(directory):
    global DATA
    DATA = Path(directory)
    visits,e = cohort()
    pool = e[e.grupo=="train"]
    t = pool[["g","v","death"]].min(axis=1).fillna(pool["last"])-pool["first"]
    strata = np.where(t>6*MONTH,0,np.where(pool.event==0,-1,pool.event))
    fit,val = train_test_split(pool.index,test_size=.30,stratify=strata,random_state=SEED)
    assert fingerprint(pool.loc[fit])=="34fe0cc6a9021c86ec8085243acabad4acdf4385204683f4f02b39b30474862a"
    assert fingerprint(pool.loc[val])=="3e1ec09dc5c9bd0cf7f51c5266b517eb3a5b37a2617e6433489035eac11098b4"
    w = build(visits,pool)
    train = w[w.id.isin(fit)].copy()
    valid = w[w.id.isin(val)].copy()
    assert len(train)==17106 and len(valid)==7526
    return train,valid

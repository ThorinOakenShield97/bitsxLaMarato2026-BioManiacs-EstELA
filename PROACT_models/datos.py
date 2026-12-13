"""Cohorte, partición por persona y variables disponibles en la visita."""
from pathlib import Path
import hashlib
import os
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

HERE = Path(__file__).resolve().parent
# Los CSV de PRO-ACT no se distribuyen con el repositorio. Ver README.md.
DATA = Path(os.environ.get("PROACT_DIR",HERE / "data" / "2026_07_28_PROACT_ALL_FORMS"))
MONTH = 30.44
SEED = 2026
LABELS = ["Sin evento", "Gastrostomía", "Ventilación", "Ambas", "Muerte"]
FEATURES = ["edad", "mujer", "inicio_bulbar", "meses_inicio", "bulbar",
            "respiratoria", "motora", "vc", "svc", "cambio_peso",
            "pend_bulbar", "pend_resp", "pend_vc", "imc"]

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
    has_g,has_v = w.g<=w.day,w.v<=w.day
    w["state"] = has_g.astype(int)+2*has_v.astype(int)
    future = pd.DataFrame({"g":w.g.where(~has_g),"v":w.v.where(~has_v)})
    next_day = future.min(axis=1)
    w["y"] = np.select([future.g==future.v,next_day==future.g,next_day==future.v,w.death.notna()],[3,1,2,4],0)
    w["time"] = next_day.fillna(w.death).fillna(w["last"])-w.day
    w = w[w.time>0].copy()
    assert (w.loc[w.state==0,"y"]==w.loc[w.state==0,"event"]).all()
    demo = read("DEMOGRAPHICS").set_index("id")
    w["edad"] = w.id.map(demo.Age)
    w["mujer"] = w.id.map(demo.Sex.str.lower().map({"female":1,"male":0}))
    h = read("ALSHISTORY")
    known = h.Site_of_Onset.notna() | h.filter(regex="^Site_of_Onset___").eq(1).any(axis=1)
    h["inicio_bulbar"] = (h.Site_of_Onset.str.contains("bulbar",case=False,na=False) |
        h.Site_of_Onset___Bulbar.eq(1) | h.Site_of_Onset___Limb_and_Bulbar.eq(1)).astype(float).where(known)
    h["day"] = h.Subject_ALS_History_Delta
    h["onset"] = h.Onset_Delta.where(h.Onset_Delta.between(-3650,0))
    for col in ["inicio_bulbar","onset"]:
        w = recent(w,h,[col],5000)
    w["meses_inicio"] = (w.day-w.onset).clip(lower=0)/MONTH
    for name,delta in [("FVC","Forced_Vital_Capacity_Delta"),("SVC","Slow_vital_Capacity_Delta")]:
        z = read(name).rename(columns={delta:"day"})
        z[name] = z.filter(regex="^pct_of_Normal").apply(lambda c:c.where(c.between(10,200))).max(axis=1)
        w = recent(w,z,[name],90)
    w["vc"] = w.FVC.fillna(w.SVC)
    w["svc"] = w.FVC.isna().astype(float).where(w.vc.notna())
    z = read("VITALSIGNS").rename(columns={"Vital_Signs_Delta":"day"})
    kg = z.Weight*z.Weight_Units.map({"kg":1,"Kilograms":1,"Pounds":.453592})
    height = z.Height*z.Height_Units.map({"Centimeters":.01,"cm":.01,"Inches":.0254})
    z["kg"] = kg.where(kg.between(20,300))
    z["height"] = height.where(height.between(1,2.5))
    w = recent(w,z,["kg"],60)
    w = recent(w,z,["height"],5000)
    w["imc"] = (w.kg/w.height**2).where(lambda x:x.between(12,60))
    baseline = z.dropna(subset=["day","kg"]).sort_values("day").groupby("id").kg.first()
    w["cambio_peso"] = (100*(w.kg/w.id.map(baseline)-1)).where(lambda x:x.abs()<=30)
    # Diferencia con la última visita de al menos 30 días atrás, sin mezclar FVC y SVC.
    prev = w[["id","day","bulbar","respiratoria","vc","svc"]].copy()
    prev["when"] = prev.day+30
    left = w[["id","day"]].rename(columns={"day":"when"}).reset_index()
    old = pd.merge_asof(left.sort_values("when"),prev.sort_values("when"),on="when",by="id",
                        tolerance=150.,direction="backward").set_index("index").sort_index()
    for col,slope in [("bulbar","pend_bulbar"),("respiratoria","pend_resp"),("vc","pend_vc")]:
        w[slope] = (w[col]-old[col])*MONTH/(w.day-old.day)
    w["pend_vc"] = w.pend_vc.where(w.svc==old.svc)
    return w


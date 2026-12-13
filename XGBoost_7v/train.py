"""Entrenamiento y evaluación reproducibles en PRO-ACT 2026_07_28."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, f1_score
from xgboost import XGBClassifier
from data import prepare, SEED, MONTH
from predict import ROOT, FEATURES, LABELS, Model, export

def fit(rows):
    prep=make_pipeline(SimpleImputer(strategy="median",add_indicator=True),StandardScaler())
    x=prep.fit_transform(rows[FEATURES])
    t,y=rows.time.to_numpy()/MONTH,rows.y.to_numpy()
    # La última fracción censurada no equivale a un mes completo sin evento.
    n=np.minimum(12,np.where(y>0,np.ceil(t),np.floor(t))).astype(int)
    i=np.repeat(np.arange(len(n)),n)
    month=np.arange(1,len(i)+1)-np.repeat(n.cumsum()-n,n)
    outcome=np.where(month==np.ceil(t[i]),y[i],0)
    s=month/12
    design=np.column_stack([x[i],s,s*s])
    model=XGBClassifier(n_estimators=100,max_depth=3,learning_rate=.08,
        min_child_weight=15,reg_lambda=5,n_jobs=4,tree_method="hist",
        random_state=SEED,objective="multi:softprob")
    return prep,model.fit(design,outcome)

def observed(rows,h):
    t,y=rows.time.to_numpy(),rows.y.to_numpy()
    horizon=h*MONTH
    event=(y>0)&(t<=horizon)
    keep=event|(t>horizon)
    # Ponderación de censura Kaplan-Meier marginal.
    dates,count=np.unique(t[(y==0)&(t<=horizon)],return_counts=True)
    risk=len(t)-np.searchsorted(np.sort(t),dates)
    g=np.r_[1.,np.cumprod(1-count/risk)]
    weights=1/np.where(event,g[np.searchsorted(dates,t)],g[-1])[keep]
    return keep,np.where(event,y,0)[keep],weights

def thresholds(first,p):
    use,y,w=observed(first,6)
    grid=np.arange(199,0,-1)/200
    cuts=[]
    for k in range(1,5):
        pred=p[use,k,None]>=grid
        target=w*(y==k)
        f=2*(target@pred)/(target.sum()+w@pred)
        cuts.append(float(grid[f.argmax()]))
    ratios=p[use,1:]/cuts
    hat=np.where(ratios.max(1)>=1,ratios.argmax(1)+1,0)
    return cuts,f1_score(y,hat,average="macro",sample_weight=w)

def evaluate(v,p):
    metrics=[]
    for h in (3,6,12):
        use,y,w=observed(v,h)
        q=p[use,h-1]
        auc=[roc_auc_score(y==k,q[:,k],sample_weight=w) for k in range(5)]
        metrics.append(dict(meses=h,personas=v.loc[use,"id"].nunique(),visitas=int(sum(use)),
            brier=np.average(((np.eye(5)[y]-q)**2).sum(1),weights=w),
            auc_macro=np.mean(auc),f1_macro=f1_score(y,q.argmax(1),average="macro",sample_weight=w),
            **{"auc_"+label:a for label,a in zip(LABELS,auc)}))
    return pd.DataFrame(metrics)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("data",type=Path,help="Carpeta de CSV de PRO-ACT")
    parser.add_argument("--out",type=Path,default=ROOT/"retrained")
    args=parser.parse_args()
    if args.out.resolve()==(ROOT/"artifacts").resolve():
        parser.error("Usa una carpeta distinta de artifacts para conservar la referencia")
    a,v=prepare(args.data)
    prep,clf=fit(a)
    first=(v.day==v["first"]).to_numpy()
    # Obtener los cortes en la primera visita de validación.
    x=prep.transform(v.loc[first,FEATURES])
    q=np.zeros((len(x),5))
    q[:,0]=1
    for m in range(1,7):
        s=np.full(len(x),m/12)
        h=clf.predict_proba(np.column_stack([x,s,s*s]))
        q[:,1:]+=q[:,[0]]*h[:,1:]
        q[:,0]*=h[:,0]
    cuts,f=thresholds(v[first],q)
    export(args.out,prep,clf,cuts)
    p=Model(args.out).risks(v[FEATURES])
    np.testing.assert_allclose(p[first,5],q,atol=1e-7)
    metrics=evaluate(v,p)
    metrics.to_csv(args.out/"metrics.csv",index=False)
    print(metrics.to_string(index=False))
    print("Cortes experimentales, F1 en primera visita",cuts,f)
    ref=Model()
    diff=np.max(np.abs(p-ref.risks(v[FEATURES])))
    print("Diferencia máxima de probabilidades respecto a la referencia",diff)
    if diff>1e-6 or not np.allclose(cuts,ref.cfg["thresholds_6m"]):
        raise RuntimeError("Resultados diferentes. Revisa las versiones y los datos.")

if __name__=="__main__":
    main()


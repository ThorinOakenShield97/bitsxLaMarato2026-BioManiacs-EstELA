"""Entrenamiento sin acceso a las visitas del test y predicción por visita."""
import sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier
from datos import HERE, MONTH, SEED, FEATURES, LABELS, cohort, build, fingerprint

def design(x,month,extended=False):
    m = np.broadcast_to(month,len(x))/12
    if extended:
        return np.column_stack([x,m,m*m,m*x[:,4],m*x[:,5]])
    return np.column_stack([x,m,m*m])

def intervals(w,x,extended=False):
    # La última fracción de mes censurada nunca se etiqueta como mes completo.
    t,y = w.time.to_numpy()/MONTH,w.y.to_numpy()
    n = np.minimum(12,np.where(y>0,np.ceil(t),np.floor(t))).astype(int)
    i = np.repeat(np.arange(len(n)),n)
    month = np.arange(1,len(i)+1)-np.repeat(n.cumsum()-n,n)
    target = np.where(month==np.ceil(t[i]),y[i],0)
    return design(x[i],month,extended),target

def cox_fit(w,x):
    """Verosimilitud parcial penalizada, empates de Breslow, una causa por ajuste."""
    time = np.minimum(w.time.to_numpy(),12*MONTH)
    y = np.where(w.time<=12*MONTH,w.y,0)
    order = np.argsort(-time)
    t,x,y = time[order],x[order],y[order]
    fits = []
    for cause in range(1,5):
        cases = y==cause
        dates,counts = np.unique(t[cases],return_counts=True)
        last = np.searchsorted(-t,-dates,side="right")-1
        obs = x[cases].sum(axis=0)
        def objective(beta):
            risk = np.exp(x@beta)
            denom = risk.cumsum()[last]
            weights = np.zeros(len(x))
            weights[last] = counts/denom
            grad = x.T@(risk*weights[::-1].cumsum()[::-1])-obs
            return counts@np.log(denom)-obs@beta+5*(beta@beta),grad+10*beta
        fit = minimize(objective,np.zeros(x.shape[1]),jac=True,method="L-BFGS-B")
        if not fit.success:
            raise RuntimeError(fit.message)
        jumps = counts/np.exp(x@fit.x).cumsum()[last]
        fits.append((dates,fit.x,jumps))
    return fits

def cox_predict(fits,x):
    dates = np.unique(np.concatenate([f[0] for f in fits]))
    jumps = np.zeros((len(dates),4))
    for k,(d,b,h) in enumerate(fits):
        jumps[np.searchsorted(dates,d),k] = h
    risk = np.exp(x@np.column_stack([f[1] for f in fits]))
    prob = np.zeros((len(x),5))
    prob[:,0] = 1
    result = []
    j = 0
    for m in range(1,13):
        while j<len(dates) and dates[j]<=m*MONTH:
            hazards = risk*jumps[j]
            total = hazards.sum(axis=1)
            mass = prob[:,0]*(-np.expm1(-total))
            prob[:,1:] += hazards*(mass/total)[:,None]
            prob[:,0] -= mass
            j += 1
        result.append(prob.copy())
    return np.stack(result,axis=1)

def predict(bundle,frame,model,state=0):
    """Devuelve [visita, mes 1..12, sin cambio/G/V/ambas/muerte] para el siguiente evento."""
    if state and model!="M4":
        raise ValueError("Solo M4 admite intervenciones previas")
    x = bundle["prep"].transform(frame[FEATURES])
    if model=="M2":
        return cox_predict(bundle["M2"],x)
    clf = bundle[model][state] if model=="M4" else bundle[model]
    prob = np.zeros((len(x),5))
    prob[:,0] = 1
    result = []
    for month in range(1,13):
        q = clf.predict_proba(design(x,month,model=="M4"))
        prob[:,clf.classes_[1:]] += prob[:,[0]]*q[:,1:]
        prob[:,0] *= q[:,0]
        result.append(prob.copy())
    return np.stack(result,axis=1)

def train(w,signature):
    assert set(w.grupo)=={"train"}
    initial = w[w.state==0]
    prep = make_pipeline(SimpleImputer(strategy="median",add_indicator=True),StandardScaler())
    x = prep.fit_transform(initial[FEATURES])
    bundle = dict(prep=prep,split=signature,features=FEATURES,labels=LABELS)
    X,y = intervals(initial,x)
    print("Intervalos M1/M3",np.bincount(y),flush=True)
    bundle["M1"] = LogisticRegression(alpha=10.,max_iter=800).fit(X,y)
    bundle["M2"] = cox_fit(initial,x)
    bundle["M3"] = XGBClassifier(n_estimators=100,max_depth=3,learning_rate=.08,
        min_child_weight=15,reg_lambda=5,n_jobs=4,tree_method="hist",
        random_state=SEED,objective="multi:softprob").fit(X,y)
    bundle["M4"] = {}
    for state,rows in w.groupby("state"):
        X,y = intervals(rows,prep.transform(rows[FEATURES]),True)
        bundle["M4"][state] = LogisticRegression(alpha=1/.03,max_iter=800).fit(X,y)
        print("Estado M4",state,np.bincount(y,minlength=5),flush=True)
    return bundle

def check(bundle,w):
    for state,rows in w.groupby("state"):
        sample = rows.sample(min(500,len(rows)),random_state=SEED)
        for model in (["M1","M2","M3","M4"] if state==0 else ["M4"]):
            p = predict(bundle,sample,model,state)
            assert p.shape==(len(sample),12,5) and np.isfinite(p).all()
            assert np.allclose(p.sum(axis=2),1) and p.min()>=-1e-10
            assert np.all(np.diff(p[:,:,1:],axis=1)>=-1e-10)
            assert np.all(np.diff(p[:,:,0],axis=1)<=1e-10)
            forbidden = {0:[],1:[1,3],2:[2,3],3:[1,2,3]}[state]
            assert not p[:,:,forbidden].any()

if __name__=="__main__":
    w,e = cohort()
    print(pd.crosstab(e.grupo,e.event))
    visits = build(w,e[e.grupo=="train"])
    print("Visitas por estado",visits.groupby("state").size().to_dict())
    bundle = train(visits,fingerprint(e))
    path = Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"modelos.joblib"
    joblib.dump(bundle,path,compress=3)
    check(joblib.load(path),visits)
    print("Verificación completada. Test reservado.")


"""Inferencia local. Solo requiere NumPy y XGBoost, sin datos de entrenamiento."""
import argparse
import json
from pathlib import Path
import numpy as np
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parent
FEATURES = ["edad","meses_inicio","bulbar","respiratoria","motora","vc","cambio_peso"]
LABELS = ["sin_evento","gastrostomia","ventilacion","ambas","muerte"]
LIMITS = [(0,125),(0,600),(0,12),(0,8),(0,20),(10,200),(-30,30)]

def export(folder, prep, clf, cuts):
    folder = Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    assert list(prep.feature_names_in_) == FEATURES and clf.n_features_in_ == 16
    assert list(clf.classes_) == list(range(5))
    cfg = dict(features=FEATURES, labels=LABELS, median=prep[0].statistics_.tolist(),
               indicators=prep[0].indicator_.features_.tolist(), mean=prep[1].mean_.tolist(),
               scale=prep[1].scale_.tolist(), thresholds_6m=list(cuts))
    (folder/"config.json").write_text(json.dumps(cfg,indent=2)+"\n",encoding="utf-8")
    clf.save_model(folder/"model.ubj")

class Model:
    def __init__(self, folder=ROOT/"artifacts"):
        folder = Path(folder)
        self.cfg = json.loads((folder/"config.json").read_text(encoding="utf-8"))
        if self.cfg["features"] != FEATURES or self.cfg["labels"] != LABELS:
            raise ValueError("Configuración incompatible")
        self.clf = XGBClassifier(n_jobs=2)
        self.clf.load_model(folder/"model.ubj")

    def risks(self, values):
        """Matriz de entradas en orden FEATURES. Devuelve N x 12 meses x 5 clases."""
        raw = np.asarray(values,dtype=float)
        if raw.ndim != 2 or raw.shape[1] != 7:
            raise ValueError("Se esperan siete columnas")
        cfg = self.cfg
        missing = np.isnan(raw)
        x = np.column_stack([np.where(missing,cfg["median"],raw),missing[:,cfg["indicators"]]])
        x = (x-cfg["mean"])/cfg["scale"]
        p = np.zeros((len(x),5))
        p[:,0] = 1.
        curves = []
        for m in range(1,13):
            t = np.full(len(x),m/12)
            q = self.clf.predict_proba(np.column_stack([x,t,t*t]))
            p[:,1:] += p[:,[0]]*q[:,1:]
            p[:,0] *= q[:,0]
            curves.append(p.copy())
        return np.stack(curves,axis=1)

    def predict(self, visit, thresholds=False):
        if not isinstance(visit,dict) or set(visit)!=set(FEATURES):
            raise ValueError(f"Indica exactamente {FEATURES}. Para un dato ausente usa null.")
        row = [visit[k] for k in FEATURES]
        if all(v is None for v in row):
            raise ValueError("Visita vacía")
        for key,v,(lo,hi) in zip(FEATURES,row,LIMITS):
            if v is not None and (type(v) not in [float,int] or not lo<=v<=hi):
                raise ValueError(f"{key} fuera del intervalo {lo} a {hi}")
        p = self.risks([row])[0]
        result = {f"{m}m":dict(zip(LABELS,p[m-1].tolist())) for m in (3,6,12)}
        if thresholds:
            ratios = p[5,1:]/self.cfg["thresholds_6m"]
            result["clase_experimental_6m"] = LABELS[1+int(ratios.argmax()) if ratios.max()>=1 else 0]
        return result

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("json",type=Path,nargs="?",default=ROOT/"example.json")
    parser.add_argument("--umbrales",action="store_true")
    args=parser.parse_args()
    print(json.dumps(Model().predict(json.loads(args.json.read_text(encoding="utf-8")),args.umbrales),indent=2))


"""Pruebas reproducibles sin evaluar el test.

Uso: python verificar.py [ruta/a/modelos.joblib]
"""
import sys
from pathlib import Path
from modelos import HERE, MONTH, intervals, check, joblib, pd, np, predict
from datos import DATA, cohort, build, fingerprint, FEATURES

# Valores obtenidos con los CSV de PRO-ACT 2026_07_28_PROACT_ALL_FORMS y requirements.txt.
SPLIT = "08d20fc481d73c6b3c0079fbf1400252d06137347b54d2158ec8356e36bf9adf"
# Probabilidad media a 6 meses en las visitas de entrenamiento sin intervención previa.
# Orden: sin evento, gastrostomía, ventilación, ambas, muerte.
REFERENCE = {
    "M1": [0.73651237, 0.07305137, 0.14616631, 0.0198272, 0.02444275],
    "M2": [0.73800744, 0.0723738, 0.14631424, 0.02029541, 0.02300911],
    "M3": [0.71877546, 0.07984503, 0.15222638, 0.02273235, 0.02642078],
    "M4": [0.74100146, 0.0725594, 0.14253837, 0.01966633, 0.02423445],
}
NEEDED = ["ALSFRS", "DEATHDATA", "DEMOGRAPHICS", "ALSHISTORY", "FVC", "SVC", "VITALSIGNS"]

def main(path):
    missing = [n for n in NEEDED if not (DATA / f"F_PROACT_{n}.csv").exists()]
    if missing:
        sys.exit(f"Faltan CSV de PRO-ACT en {DATA}: {missing}. Ver README.md (PROACT_DIR).")
    # Una censura parcial no aporta un mes completo. Los eventos sí se incluyen.
    dates = pd.DataFrame({"time":[12,MONTH,31,31,366,11],"y":[0,0,0,1,2,4]})
    _,y = intervals(dates,np.ones((6,14)))
    assert y.tolist()==[0,0,0,1]+[0]*12+[4]
    bundle = joblib.load(path)
    visits,e = cohort()
    assert fingerprint(e)==SPLIT, "La partición no coincide: revisa la versión de los datos y de los paquetes"
    assert bundle["split"]==SPLIT
    train = e[e.grupo=="train"]
    w = build(visits,train)
    assert set(w.id)==set(train.index)
    check(bundle,w)
    # Modificar el futuro funcional no debe cambiar predictores pasados.
    altered = visits.copy()
    altered.loc[altered.day>90,["bulbar","respiratoria","motora"]] = -99
    past = build(altered,train)
    pd.testing.assert_frame_equal(w.loc[w.day<=90,FEATURES],past.loc[past.day<=90,FEATURES])
    sample = w[w.state==0].iloc[:50]
    initial = w[w.state==0]
    for name in ["M1","M2","M3","M4"]:
        p = predict(bundle,sample,name)
        assert np.allclose(p[:1],predict(bundle,sample.iloc[:1],name),atol=1e-6)
        mean = predict(bundle,initial,name)[:,5,:].mean(axis=0)
        assert np.allclose(mean,REFERENCE[name],atol=1e-6), (name,mean.tolist())
    print("OK: partición, censura, predictores anteriores, probabilidades, transiciones")
    print("OK: los cuatro modelos reproducen las predicciones de referencia")
    print("Huella de partición",bundle["split"])

if __name__=="__main__":
    main(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"modelos.joblib")

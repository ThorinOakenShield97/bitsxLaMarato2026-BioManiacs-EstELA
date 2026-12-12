"""
test_app.py — Comprueba que el motor de la app (app/motor.py, que solo usa el JSON) reproduce
exactamente el modelo landmark de src/03_modelo_landmark.py.

Se ejecuta en local (necesita data/processed/, que no está en git; si falta, los tests se saltan):
    .venv/bin/python modelo_FINAL/tests/test_app.py
o, con pytest instalado:  pytest modelo_FINAL/tests
"""
import importlib.util
import math
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

MODELO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MODELO / "app"))
import motor  # noqa: E402

PROC = MODELO / "data/processed"
TOL = 1e-9
COLS = ["bulbar", "respiratoria", "vc", "vc_tipo", "peso_pct_cambio", "dfs", "pend_bulbar",
        "pend_vc", "edad", "sexo_mujer", "inicio_bulbar", "meses_desde_inicio",
        # variables de los bloques del modelo final (03b_ablacion.py)
        "R_1_Dyspnea", "R_2_Orthopnea", "ALSFRS_R_Total", "pend_resp_3m", "grip_kg"]
_cache = {}


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, MODELO / "src" / archivo)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _hay_datos():
    return (PROC / "landmarks.parquet").exists()


def _modelo_03():
    """Reajusta el modelo final como en 03 (mismos datos y función) y lo guarda en caché."""
    if "res" not in _cache:
        lm = _cargar("modelo_landmark", "03_modelo_landmark.py")
        filas = pd.read_parquet(PROC / "landmarks.parquet")
        L = filas.drop_duplicates("landmark_id").drop(columns=["s", "y"]).reset_index(drop=True)
        modelo = motor.cargar_modelo()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            par = lm.aprender(L, modelo["forma_horizonte"])
            res, cols = lm.ajustar(filas, par)
        _cache.update(lm=lm, L=L, par=par, res=res, cols=cols, modelo=modelo)
    return _cache


def _comparar(df):
    c = _modelo_03()
    ref = c["lm"].predecir_cif(c["res"], c["par"], df.reset_index(drop=True))
    for i, fila in enumerate(df.reset_index(drop=True).to_dict("records")):
        x = {k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in fila.items()}
        app = motor.incidencia_acumulada(x, c["modelo"])
        dif = np.abs(app - ref[i]).max()
        assert dif < TOL, f"fila {i}: diferencia {dif:.2e}\n{fila}"
    return len(df)


def test_json_coincide_con_03():
    if not _hay_datos():
        print("SALTADO (no hay data/processed)"); return
    c = _modelo_03()
    m = c["modelo"]
    assert c["cols"] == m["variables"], "orden de variables distinto"
    for j, cat in enumerate(motor.CATEGORIAS[1:]):
        for i, v in enumerate(c["cols"]):
            assert abs(c["res"].params.iloc[i, j] - m["coeficientes"][cat][v]) < 1e-10, (cat, v)
    for v, med in c["par"]["medianas"].items():
        assert abs(med - m["medianas_imputacion"][v]) < 1e-12, v


def test_landmarks_reales():
    if not _hay_datos():
        print("SALTADO (no hay data/processed)"); return
    L = _modelo_03()["L"]
    rng = np.random.default_rng(0)
    muestra = L.iloc[rng.choice(len(L), 60, replace=False)][COLS]
    # Incluir a propósito filas con ausentes e inicio desconocido / SVC
    extra = pd.concat([L[L.vc.isna()].head(5), L[L.dfs.isna()].head(5),
                       L[L.inicio_bulbar == "desconocido"].head(5), L[L.vc_tipo == "SVC"].head(5),
                       L[L.edad.isna()].head(5)])[COLS]
    n = _comparar(pd.concat([muestra, extra]))
    print(f"  {n} landmarks reales: diferencia máxima < {TOL:g}")


def test_vectores_sinteticos():
    if not _hay_datos():
        print("SALTADO (no hay data/processed)"); return
    nan = float("nan")
    filas = [
        # bulbar, resp, vc, tipo, peso, dfs, pend_b, pend_vc, edad, mujer, inicio, meses
        (12, 12, 100, "FVC", 0, 0.2, 0, 0, 45, 0, "no_bulbar", 30),
        (6, 11, 70, "FVC", -8, 1.2, -0.8, -3, 68, 1, "bulbar", 12),
        (11, 8, 45, "SVC", -3, 0.9, -0.1, -6, 59, 0, "no_bulbar", 20),
        (9, 10, nan, None, nan, nan, nan, nan, nan, nan, "desconocido", nan),
        (3, 7, 27, "FVC", -15, 2.5, -1.5, -15, 80, 1, "bulbar", 6),
        (12, 12, 130, "SVC", 10, 0.05, 0.8, 8, 25, 0, "no_bulbar", 70),
        (10, 12, 85, "FVC", -1, nan, 0, -1, 55, 1, "no_bulbar", nan),
    ]
    df = pd.DataFrame(filas, columns=COLS[:12])
    extra = [(3, 4, 40, -0.3, 20.0), (1, 2, 22, nan, nan), (4, 3, 33, -1.5, 8.0), (nan, nan, nan, nan, nan),
             (0, 1, 10, -2.5, 0.0), (4, 4, 48, 1.0, 55.0), (3, 4, 39, 0.0, nan)]
    df[COLS[12:]] = pd.DataFrame(extra, columns=COLS[12:])
    n = _comparar(df)
    print(f"  {n} vectores sintéticos (con ausentes y extremos): diferencia máxima < {TOL:g}")


def test_pendientes_como_01():
    """Las pendientes del motor coinciden con pendiente_ventana de 01_preparar_datos.py."""
    m01 = _cargar("preparar", "01_preparar_datos.py")
    visitas = [(0, 12), (20, 12), (45, 11), (75, 11), (130, 10), (200, 9), (260, 7), (300, None)]
    dias = [d for d, _ in visitas]
    vals = [v for _, v in visitas]
    puntos = pd.DataFrame({"subject_id": 1, "dia": dias, "y": [np.nan if v is None else v for v in vals]})
    consultas = pd.DataFrame({"subject_id": 1, "dia": dias})
    ref = m01.pendiente_ventana(puntos, "dia", "y", consultas)
    for d, r in zip(dias, ref):
        app = motor._pendiente(dias, vals, d)
        if math.isnan(r):
            assert app is None, (d, app)
        else:
            assert abs(app - r) < 1e-12, (d, app, r)


def test_variables_por_visita():
    pac = {"edad": 60, "sexo_mujer": 1, "inicio_bulbar": "bulbar", "meses_inicio_primera": 10,
           "visitas": [{"mes": 0, "bulbar": 10, "respiratoria": 12, "total": 40, "vc": 90,
                        "vc_tipo": "FVC", "peso": 60},
                       {"mes": 4, "bulbar": 8, "respiratoria": 12, "total": 36, "vc": None,
                        "peso": 57}]}
    x0, x1 = motor.variables_por_visita(pac)
    assert abs(x0["dfs"] - 0.8) < 1e-12
    assert abs(x1["meses_desde_inicio"] - 14) < 1e-12 and abs(x1["dfs"] - 12 / 14) < 1e-12
    assert abs(x1["peso_pct_cambio"] + 5) < 1e-12
    assert x1["vc"] is None              # última capacidad vital hace > 90 días
    assert abs(x1["pend_bulbar"] - (-0.5)) < 1e-12   # 2 puntos en 4 meses


if __name__ == "__main__":
    pruebas = [v for k, v in dict(globals()).items() if k.startswith("test_") and callable(v)]
    fallos = 0
    for t in pruebas:
        try:
            t()
            print(f"OK    {t.__name__}")
        except AssertionError as e:
            fallos += 1
            print(f"FALLO {t.__name__}: {e}")
    print(f"\n{len(pruebas) - fallos}/{len(pruebas)} tests superados")
    sys.exit(1 if fallos else 0)

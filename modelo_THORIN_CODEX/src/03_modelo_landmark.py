#!/usr/bin/env python3
"""
03_modelo_landmark.py  (MODELO PRINCIPAL)
Super-landmarking en tiempo discreto con riesgos competitivos (regresión logística multinomial).

Cada fila: landmark t0 (visita sin evento previo) × mes de horizonte s = 1..12, con las
covariables de t0 congeladas. Salida: 0 sin evento, 1 solo gastrostomía, 2 solo VNI, 3 ambos,
4 muerte. Reloj: meses desde el inicio de síntomas (con indicador) + horizonte s
(NO meses desde la entrada al ensayo, que no existe fuera de PRO-ACT).

1. Validación cruzada 5 folds agrupada por subject_id (misma semilla y folds para todos los
   modelos): elige la forma del horizonte (tramos 1-2/3-6/7-12 o lineal + cuadrático) por
   calibración y compara con el modelo mensual (03_modelo_multinomial.py) con covariables
   congeladas.
2. AUC a 6 y 12 meses por causa con IC 95 % (bootstrap por paciente) y calibración frente a
   Aalen-Johansen; landmark principal = primera visita, complemento = todas las visitas.
3. Modelo final con todos los pacientes y errores estándar agrupados por subject_id.

Entrada: data/processed/landmarks.parquet, persona_mes.parquet
Salida:  results/odds_ratios.csv/.png, results/metricas.md, results/modelo_coeficientes.json,
         results/calibracion_landmark_{primera,todas}.png, results/calibracion_modelo_mensual.png,
         data/processed/predicciones_cv.parquet (intermedio, no se sube)
"""
import contextlib
import importlib.util
import io
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression
from lifelines import KaplanMeierFitter

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_THORIN_CODEX/
PROC = RAIZ / "data/processed"
RES = RAIZ / "results"
DIAS_MES = 30.44
SEMILLA = 42
N_FOLDS = 5
HMAX = 12
N_BOOT = 500
BOOT_MAX_SEG = 180     # si el bootstrap se prevé más largo, se baja a 200 réplicas
MIN_AUSENTE = 0.01     # fracción mínima de ausentes para crear indicador

# Reutiliza el modelo mensual (comparación) y utilidades comunes
_spec = importlib.util.spec_from_file_location("mensual", RAIZ / "src/03_modelo_multinomial.py")
mens = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mens)
CATEGORIAS, CAUSAS, HORIZONTES_EVAL = mens.CATEGORIAS, mens.CAUSAS, mens.HORIZONTES_EVAL

CONTINUAS = dict(mens.CONTINUAS)
CONTINUAS["meses_desde_inicio"] = (12, "por 12 meses más desde el inicio de síntomas")
BINARIAS = {"sexo_mujer": "mujer vs hombre",
            "vc_SVC": "capacidad vital medida con SVC vs FVC",
            "inicio_bulbar": "inicio bulbar vs no bulbar",
            "inicio_desconocido": "inicio desconocido vs no bulbar"}
HORIZONTE = {
    "tramos": {"s_3_6": "horizonte meses 3-6 vs 1-2", "s_7_12": "horizonte meses 7-12 vs 1-2"},
    "cuadratico": {"s": "horizonte, término lineal (por 1 mes)",
                   "s2": "horizonte, término cuadrático (por 1 mes²)"},
}


# --------------------------------------------------------------------------- #
# Diseño
# --------------------------------------------------------------------------- #
def aprender(Ltr, forma):
    """Parámetros aprendidos SOLO con los landmarks de train."""
    par = {"forma_horizonte": forma,
           "medianas": {c: float(Ltr[c].median()) for c in CONTINUAS},
           "moda_sexo": float(Ltr.sexo_mujer.mode().iloc[0])}
    # Indicador de ausente solo si hay >= 1 % de ausentes en train (con menos, el indicador
    # separa perfectamente y MNLogit no converge: se imputa solo con la mediana). Si dos
    # indicadores coinciden en > 99,5 % de los landmarks (dfs ausente ~ inicio ausente) se deja
    # uno solo para evitar colinealidad.
    ind, alias = [], {}
    for c in CONTINUAS:
        m = Ltr[c].isna().to_numpy()
        if m.mean() < MIN_AUSENTE:
            continue
        dup = next((k for k in ind if (Ltr[k].isna().to_numpy() == m).mean() > 0.995), None)
        if dup:
            alias[c] = dup
        else:
            ind.append(c)
    par["indicadores"], par["alias_indicadores"] = ind, alias
    return par


def terminos_horizonte(s, forma):
    s = np.asarray(s, dtype=float)
    if forma == "tramos":
        return {"s_3_6": ((s >= 3) & (s <= 6)).astype(float), "s_7_12": (s >= 7).astype(float)}
    return {"s": s, "s2": s ** 2}


def disenar(df, par, s):
    X = pd.DataFrame(index=df.index)
    X["const"] = 1.0
    for c in par["indicadores"]:
        X[f"{c}_ausente"] = df[c].isna().astype(float).to_numpy()
    for c in CONTINUAS:
        X[c] = df[c].fillna(par["medianas"][c]).astype(float).to_numpy()
    X["sexo_mujer"] = df.sexo_mujer.fillna(par["moda_sexo"]).astype(float).to_numpy()
    X["vc_SVC"] = (df.vc_tipo == "SVC").astype(float).to_numpy()
    X["inicio_bulbar"] = (df.inicio_bulbar == "bulbar").astype(float).to_numpy()
    X["inicio_desconocido"] = (df.inicio_bulbar == "desconocido").astype(float).to_numpy()
    for k, v in terminos_horizonte(s, par["forma_horizonte"]).items():
        X[k] = v
    return X


def ajustar(filas, par, agrupado=False):
    X = disenar(filas, par, filas.s.to_numpy())
    kw = {}
    if agrupado:
        kw = {"cov_type": "cluster", "cov_kwds": {"groups": filas.subject_id.to_numpy()}}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            res = sm.MNLogit(filas.y.to_numpy(), X).fit(method="newton", maxiter=200, disp=False, **kw)
            if res.mle_retvals.get("converged") and np.isfinite(res.bse.to_numpy()).all():
                return res, list(X.columns)
        except Exception as e:
            print(f"MNLogit landmark ({par['forma_horizonte']}) no pudo estimarse: {e}")
    # Respaldo L2 para separación/colinealidad; escalar solo con train mejora la
    # convergencia. alpha=0.1 equivale a C=10. En este respaldo no hay EE agrupados.
    from sklearn.preprocessing import StandardScaler
    xtrain = X.drop(columns=["const"])
    escalador = StandardScaler().fit(xtrain)
    modelo = LogisticRegression(alpha=0.1, solver="lbfgs", max_iter=1200)
    modelo.fit(escalador.transform(xtrain), filas.y.to_numpy())
    if modelo.n_iter_.max() >= modelo.max_iter:
        print("Aviso: LogisticRegression alcanzó max_iter; revisar convergencia.")
    return ModeloSklearnLandmark(modelo, escalador, modelo.classes_), list(X.columns)


class ModeloSklearnLandmark:
    """Adapta predict_proba al orden fijo de las cinco causas."""
    def __init__(self, modelo, escalador, clases):
        self.modelo = modelo
        self.escalador = escalador
        self.clases = np.asarray(clases, dtype=int)

    def predict(self, X):
        xin = X.drop(columns=["const"], errors="ignore")
        p = self.modelo.predict_proba(self.escalador.transform(xin))
        salida = np.zeros((len(X), 5), dtype=float)
        salida[:, self.clases] = p
        return salida


def predecir_cif(res, par, L):
    """CIF (n, 12, 5): [:, h-1, j] = P(primer evento j en (t0, t0 + h meses])."""
    n = len(L)
    cif, acum, S = np.zeros((n, HMAX, 5)), np.zeros((n, 5)), np.ones(n)
    for s in range(1, HMAX + 1):
        p = np.asarray(res.predict(disenar(L, par, np.full(n, s))))
        acum[:, 1:] += S[:, None] * p[:, 1:]
        S = S * p[:, 0]
        acum[:, 0] = S
        cif[:, s - 1] = acum
    return cif


# --------------------------------------------------------------------------- #
# Evaluación
# --------------------------------------------------------------------------- #
def casos_controles(L, H, cods):
    ev_dentro = (L.cod > 0) & (L.s_evento <= H)
    caso = ev_dentro & L.cod.isin(cods)
    control = ~caso & (ev_dentro | (L.s_evento >= H))
    return caso.to_numpy(), control.to_numpy()


def ipcw_por_causa(L, pred, H, cods, km_por_fold):
    """AUC y Brier IPCW para el primer landmark; G se estima fuera del fold evaluado.

    Los eventos competidores son controles observados. Las censuras antes de H no reciben
    peso; el peso de una observación conocida es 1/G(min(T,H)-), truncado a 20.
    """
    caso, control = casos_controles(L, H, cods)
    conocido = caso | control
    tiempo = np.minimum(L.s_evento.to_numpy(float), H)
    peso = np.zeros(len(L), dtype=float)
    for fold, idx in L.groupby("fold").indices.items():
        km = km_por_fold.get(int(fold))
        if km is None:
            continue
        t_menos = np.maximum(0.0, np.nextafter(tiempo[idx], -np.inf))
        g = np.asarray(km.predict(t_menos), dtype=float)
        peso[idx] = np.where(conocido[idx], 1.0 / np.maximum(g, 0.05), 0.0)
    ok = conocido & (peso > 0)
    if ok.sum() == 0 or len(np.unique(caso[ok])) < 2:
        return np.nan, np.nan
    auc = roc_auc_score(caso[ok], pred[ok], sample_weight=peso[ok])
    brier = np.average((pred[ok] - caso[ok].astype(float)) ** 2, weights=peso[ok])
    return float(auc), float(brier)


def evaluar(L, cif, km_por_fold=None):
    filas, calib = [], {}
    T, E = L.s_evento.to_numpy(), L.cod.to_numpy()
    for H in HORIZONTES_EVAL:
        for causa, cods in CAUSAS.items():
            pred = cif[:, H - 1, cods].sum(axis=1)
            caso, ctrl = casos_controles(L, H, cods)
            m = caso | ctrl
            auc = roc_auc_score(caso[m], pred[m])
            auc_ipcw, brier_ipcw = (np.nan, np.nan)
            # El estimador IPCW se reporta para el landmark basal, donde cada persona
            # aporta una sola fila. Para landmarks repetidos se mantiene AJ/CC.
            if km_por_fold is not None and L.primera_visita.eq(1).all():
                auc_ipcw, brier_ipcw = ipcw_por_causa(L, pred, H, cods, km_por_fold)
            dec = pd.qcut(pd.Series(pred).rank(method="first"), 10, labels=False).to_numpy()
            pts = np.array([(pred[dec == d].mean(), mens.aj_cif(T[dec == d], E[dec == d], cods, H),
                             (dec == d).sum()) for d in range(10)])
            calib[(H, causa)] = pts
            filas.append({"H": H, "causa": causa, "AUC": auc, "AUC_IPCW": auc_ipcw,
                          "Brier_IPCW": brier_ipcw, "casos": int(caso.sum()),
                          "controles": int(ctrl.sum()), "pred": pred.mean(),
                          "obs": mens.aj_cif(T, E, cods, H),
                          "ici": np.average(np.abs(pts[:, 0] - pts[:, 1]), weights=pts[:, 2])})
    return pd.DataFrame(filas), calib


def bootstrap_auc(L, cifs, n_boot, rng):
    """IC 95 % del AUC por bootstrap de pacientes (pesos = nº de veces que sale cada paciente).
    cifs: {modelo: cif}. Devuelve {(modelo, H, causa): (inf, sup)}."""
    pac, idx = np.unique(L.subject_id.to_numpy(), return_inverse=True)
    prep = []
    for H in HORIZONTES_EVAL:
        for causa, cods in CAUSAS.items():
            caso, ctrl = casos_controles(L, H, cods)
            m = caso | ctrl
            for mod, cif in cifs.items():
                prep.append(((mod, H, causa), caso[m], cif[m, H - 1][:, cods].sum(axis=1), idx[m]))
    vals = {k: [] for k, *_ in prep}
    for _ in range(n_boot):
        w_pac = np.bincount(rng.integers(0, len(pac), len(pac)), minlength=len(pac))
        for k, y, sc, ix in prep:
            w = w_pac[ix]
            ok = w > 0
            if y[ok].any() and (~y[ok]).any():
                vals[k].append(roc_auc_score(y[ok], sc[ok], sample_weight=w[ok]))
    return {k: (np.percentile(v, 2.5), np.percentile(v, 97.5)) for k, v in vals.items()}


# --------------------------------------------------------------------------- #
def main():
    t_total = time.time()
    tiempos = {}
    RES.mkdir(exist_ok=True)
    filas = pd.read_parquet(PROC / "landmarks.parquet")
    pm = pd.read_parquet(PROC / "persona_mes.parquet")
    L = (filas.drop_duplicates("landmark_id").sort_values("landmark_id")
               .reset_index(drop=True).drop(columns=["s", "y"]))
    L["k0"] = np.floor(L.t0 / DIAS_MES).astype(int)      # para el modelo mensual
    print(f"Landmarks: {len(L):,} ({L.subject_id.nunique():,} pacientes), filas landmark-mes: "
          f"{len(filas):,}")

    # Folds por paciente (mismos para todos los modelos)
    ids = np.sort(L.subject_id.unique())
    perm = np.random.default_rng(SEMILLA).permutation(ids)
    fold_de = pd.Series(np.arange(len(perm)) % N_FOLDS, index=perm)
    L["fold"] = L.subject_id.map(fold_de).to_numpy()
    filas["fold"] = filas.subject_id.map(fold_de).to_numpy()
    pm["fold"] = pm.subject_id.map(fold_de).to_numpy()

    # ---------------- 1. Validación cruzada ----------------
    t = time.time()
    oof = {m: np.zeros((len(L), HMAX, 5)) for m in ["tramos", "cuadratico", "mensual"]}
    logloss = {"tramos": [], "cuadratico": []}
    for f in range(N_FOLDS):
        te = (L.fold == f).to_numpy()
        Ltr, Lte = L[~te], L[te]
        ftr, fte = filas[filas.fold != f], filas[filas.fold == f]
        for forma in ["tramos", "cuadratico"]:
            par = aprender(Ltr, forma)
            res, _ = ajustar(ftr, par)
            oof[forma][te] = predecir_cif(res, par, Lte)
            p = np.asarray(res.predict(disenar(fte, par, fte.s.to_numpy())))
            logloss[forma].append(-np.log(np.clip(p[np.arange(len(fte)), fte.y], 1e-12, 1)).mean())
        pm_tr = pm[pm.fold != f]
        par_m = mens.aprender_parametros(pm_tr)
        with contextlib.redirect_stdout(io.StringIO()):
            res_m, medias_m, _, cols_m = mens.ajustar(pm_tr, par_m)
        oof["mensual"][te] = mens.predecir_cif(res_m, par_m, medias_m, cols_m, Lte.reset_index(drop=True))
        print(f"  fold {f + 1}/{N_FOLDS} listo ({time.time() - t:.0f} s)")
    tiempos["validación cruzada (5 folds × 3 modelos)"] = time.time() - t

    # ---------------- 2. Evaluación y elección del horizonte ----------------
    t = time.time()
    conjuntos = {"primera": (L.primera_visita == 1).to_numpy(), "todas": np.ones(len(L), bool)}
    # Estimación de G(t), distribución de censura, solo en train de cada fold y
    # usando un landmark basal por paciente. Los eventos clínicos se censuran al
    # estimar G; los pesos se aplican después a las predicciones OOF de test.
    km_por_fold = {}
    for f in range(N_FOLDS):
        train_censura = L[(L.fold != f) & (L.primera_visita == 1)]
        km = KaplanMeierFitter()
        km.fit(train_censura.s_evento.astype(float), event_observed=train_censura.cod.eq(0))
        km_por_fold[f] = km
    metricas, calibs = {}, {}
    for mod in oof:
        for cj, m in conjuntos.items():
            Ls = L[m].reset_index(drop=True)
            metricas[(mod, cj)], calibs[(mod, cj)] = evaluar(
                Ls, oof[mod][m], km_por_fold=km_por_fold)
    eleccion = pd.DataFrame({
        forma: {"error de calibración medio (pp), primera visita":
                100 * metricas[(forma, "primera")].ici.mean(),
                "error de calibración medio (pp), todas las visitas":
                100 * metricas[(forma, "todas")].ici.mean(),
                "log-loss medio por fila (CV)": np.mean(logloss[forma]),
                "AUC medio, primera visita": metricas[(forma, "primera")].AUC.mean()}
        for forma in ["tramos", "cuadratico"]})
    forma = min(["tramos", "cuadratico"], key=lambda k: eleccion.loc[
        ["error de calibración medio (pp), primera visita",
         "error de calibración medio (pp), todas las visitas"], k].mean())
    print("\nElección de la forma del horizonte (CV):")
    print(eleccion.round(4).to_string())
    print(f"→ Forma elegida: {forma}")
    tiempos["evaluación (AUC + Aalen-Johansen)"] = time.time() - t

    # ---------------- 3. Bootstrap por paciente ----------------
    t = time.time()
    rng = np.random.default_rng(SEMILLA)
    Lp = L[conjuntos["primera"]].reset_index(drop=True)
    cif_p = {"landmark": oof[forma][conjuntos["primera"]], "mensual": oof["mensual"][conjuntos["primera"]]}
    t_prueba = time.time()
    bootstrap_auc(Lp, cif_p, 5, np.random.default_rng(0))
    bootstrap_auc(L, {"landmark": oof[forma], "mensual": oof["mensual"]}, 5, np.random.default_rng(0))
    previsto = (time.time() - t_prueba) / 5 * N_BOOT
    n_boot = N_BOOT if previsto <= BOOT_MAX_SEG else 200
    print(f"\nBootstrap: previsto {previsto:.0f} s con {N_BOOT} réplicas → se usan {n_boot}")
    ic = {"primera": bootstrap_auc(Lp, cif_p, n_boot, rng),
          "todas": bootstrap_auc(L, {"landmark": oof[forma], "mensual": oof["mensual"]}, n_boot, rng)}
    tiempos[f"bootstrap por paciente ({n_boot} réplicas)"] = time.time() - t

    # ---------------- 4. Modelo final (todos los pacientes, EE agrupados) ----------------
    t = time.time()
    par = aprender(L, forma)
    res, columnas = ajustar(filas, par, agrupado=True)
    tor = tabla_or(res, columnas, forma)
    tor.to_csv(RES / "odds_ratios.csv", index=False, float_format="%.4g")
    mens.grafico_or(tor, RES / "odds_ratios.png")
    tiempos["modelo final con EE agrupados"] = time.time() - t

    # ---------------- 5. Gráficos, predicciones, métricas, JSON ----------------
    t = time.time()
    mens.grafico_calibracion(calibs[(forma, "primera")],
                             "Modelo landmark (principal) · CV 5 folds · landmark = primera visita",
                             RES / "calibracion_landmark_primera.png")
    mens.grafico_calibracion(calibs[(forma, "todas")],
                             "Modelo landmark · CV 5 folds · landmark = todas las visitas "
                             "(varias filas por paciente)", RES / "calibracion_landmark_todas.png")
    mens.grafico_calibracion(calibs[("mensual", "primera")],
                             "Modelo mensual con covariables congeladas (comparación) · CV 5 folds"
                             " · landmark = primera visita", RES / "calibracion_modelo_mensual.png")
    pred = L[["subject_id", "landmark_id", "t0", "primera_visita", "fold"]].copy()
    for h in mens.HORIZONTES_CIF:
        for c in range(1, 5):
            pred[f"cif_{CATEGORIAS[c]}_{h}m"] = oof[forma][:, h - 1, c]
        pred[f"p_respiracion_antes_o_a_la_vez_{h}m"] = oof[forma][:, h - 1, [2, 3]].sum(axis=1)
    pred.to_parquet(PROC / "predicciones_cv.parquet", index=False)

    guardar_json(res, par, columnas, forma)
    afpm = evaluar_afpm_lizio(L[conjuntos["primera"]].reset_index(drop=True),
                              oof[forma][conjuntos["primera"]])
    escribir_metricas(metricas, ic, eleccion, forma, n_boot, tor, L, filas, afpm)
    tiempos["gráficos, métricas y JSON"] = time.time() - t

    # ---------------- Resumen ----------------
    altos = [(k, r.H, r.causa, r.AUC) for k, d in metricas.items() for r in d.itertuples()
             if r.AUC > 0.95]
    if altos:
        print("¡AUC > 0,95! Revisar posible fuga:", altos)
    for cj in ["primera", "todas"]:
        print(f"\nLandmark = {cj}" + ("" if cj == "primera" else " (varias filas por paciente)"))
        print(tabla_comparativa(metricas, ic, forma, cj, md=False))
    print("\nTiempos:")
    for k, v in tiempos.items():
        print(f"  {k:<45} {v:6.1f} s")
    print(f"  {'TOTAL':<45} {time.time() - t_total:6.1f} s")


# --------------------------------------------------------------------------- #
def tabla_or(res, columnas, forma):
    filas = []
    if isinstance(res, ModeloSklearnLandmark):
        mdl = res.modelo
        clases = list(map(int, mdl.classes_))
        base = clases.index(0)
        vars_modelo = [c for c in columnas if c != "const"]
        betas = mdl.coef_ / res.escalador.scale_[None, :]
        interceptos = mdl.intercept_ - (betas * res.escalador.mean_[None, :]).sum(axis=1)
        for clase in (c for c in clases if c != 0):
            j = clases.index(clase)
            for var in columnas:
                if var == "const":
                    continue
                if var in CONTINUAS:
                    u, texto = CONTINUAS[var]
                elif var.endswith("_ausente"):
                    u, texto = 1, f"{var[:-8]} ausente (imputado con la mediana)"
                else:
                    u, texto = 1, BINARIAS.get(var) or HORIZONTE[forma].get(var, "")
                i = vars_modelo.index(var)
                b = float(betas[j, i] - betas[base, i])
                filas.append({"desenlace_vs_sin_evento": CATEGORIAS[clase], "variable": var,
                              "unidad": texto, "OR": np.exp(b * u), "IC95_inf": np.nan,
                              "IC95_sup": np.nan, "p": np.nan, "coef": b, "ee_agrupado": np.nan})
        return pd.DataFrame(filas)

    for j in range(res.params.shape[1]):
        for i, var in enumerate(columnas):
            if var == "const":
                continue
            if var in CONTINUAS:
                u, texto = CONTINUAS[var]
            elif var.endswith("_ausente"):
                u, texto = 1, f"{var[:-8]} ausente (imputado con la mediana)"
            else:
                u, texto = 1, BINARIAS.get(var) or HORIZONTE[forma].get(var, "")
            b, s = res.params.iloc[i, j], res.bse.iloc[i, j]
            lo, hi = sorted([np.exp((b - 1.96 * s) * u), np.exp((b + 1.96 * s) * u)])
            filas.append({"desenlace_vs_sin_evento": CATEGORIAS[j + 1], "variable": var,
                          "unidad": texto, "OR": np.exp(b * u), "IC95_inf": lo, "IC95_sup": hi,
                          "p": res.pvalues.iloc[i, j], "coef": b, "ee_agrupado": s})
    return pd.DataFrame(filas)


def tabla_comparativa(metricas, ic, forma, cj, md=True):
    a, b = metricas[(forma, cj)], metricas[("mensual", cj)]
    lin = []
    if md:
        lin += ["| Horizonte | Causa | Casos / controles | AUC landmark [IC 95 %] | "
                "AUC mensual [IC 95 %] | Predicho / observado landmark | "
                "Predicho / observado mensual | Error calibración landmark / mensual | "
                "AUC IPCW landmark / mensual | Brier IPCW landmark / mensual |",
                "|---|---|---|---|---|---|---|---|---|---|"]
    for ra, rb in zip(a.itertuples(), b.itertuples()):
        ia, ib = ic[cj][("landmark", ra.H, ra.causa)], ic[cj][("mensual", ra.H, ra.causa)]
        celdas = [f"{ra.H} m", ra.causa.replace("_", " "), f"{ra.casos} / {ra.controles}",
                  f"{ra.AUC:.3f} [{ia[0]:.3f}–{ia[1]:.3f}]",
                  f"{rb.AUC:.3f} [{ib[0]:.3f}–{ib[1]:.3f}]",
                  f"{100 * ra.pred:.1f} % / {100 * ra.obs:.1f} %",
                  f"{100 * rb.pred:.1f} % / {100 * rb.obs:.1f} %",
                  f"{100 * ra.ici:.1f} / {100 * rb.ici:.1f} pp"]
        if cj == "primera":
            celdas += [f"{ra.AUC_IPCW:.3f} / {rb.AUC_IPCW:.3f}",
                       f"{ra.Brier_IPCW:.3f} / {rb.Brier_IPCW:.3f}"]
        else:
            celdas += ["—", "—"]
        lin.append("| " + " | ".join(celdas) + " |" if md else "  " + " | ".join(celdas))
    return "\n".join(lin)


def evaluar_afpm_lizio(L, cif_landmark):
    """Baseline publicado de Lizio et al. (2026), fórmula AF-PM, evaluado sin reentrenar.

    AF-PM predice PEG en 6 meses con edad, subescala bulbar y FVC sentado. En PRO-ACT se
    evalúa en eventos de primera gastrostomía (solo gastro o empate), como referencia externa.
    Solo se incluyen landmarks con FVC (no SVC) y covariables completas.
    """
    from scipy.special import expit
    m = (L.vc_tipo == "FVC") & L[["edad", "bulbar", "vc"]].notna().all(axis=1)
    if not m.any():
        return "No evaluable: no hay landmarks con edad, subescala bulbar y FVC completas."
    x = L.loc[m].reset_index(drop=True)
    # Tabla 3 del AF-PM: logit(p)=3.324 + 0.073*edad - 0.694*bulbar - 0.032*FVC%.
    score = 3.324 + 0.073 * x.edad.to_numpy() - 0.694 * x.bulbar.to_numpy() - 0.032 * x.vc.to_numpy()
    p = expit(score)
    cods = [1, 3]  # gastrostomía primero o empate con VNI
    caso, control = casos_controles(x, 6, cods)
    evaluable = caso | control
    if caso[evaluable].sum() == 0 or control[evaluable].sum() == 0:
        return "No evaluable: el subconjunto con FVC no contiene casos y controles suficientes."
    auc = roc_auc_score(caso[evaluable], p[evaluable])
    # La AUC/Brier requieren estado binario conocido a 6 meses. El promedio de riesgo
    # y la incidencia AJ usan todos los landmarks con covariables, incluidos censurados.
    brier = float(np.mean((p[evaluable] - caso[evaluable].astype(float)) ** 2))
    obs = mens.aj_cif(x.s_evento.to_numpy(), x.cod.to_numpy(), cods, 6)
    pred = float(p.mean())
    # Mismas filas completas para comparar el baseline fijo con el super-landmark OOF.
    ix = np.flatnonzero(m.to_numpy())[evaluable]
    risk_lm = cif_landmark[ix, 5][:, cods].sum(axis=1)
    auc_lm = roc_auc_score(caso[evaluable], risk_lm)
    brier_lm = float(np.mean((risk_lm - caso[evaluable].astype(float)) ** 2))
    return (f"| Lizio AF-PM | {len(x):,} (AUC/Brier {int(evaluable.sum()):,}) | "
            f"{int(caso[evaluable].sum()):,} | "
            f"{auc:.3f} | {brier:.3f} | {100*pred:.1f} % / {100*obs:.1f} % | "
            f"{auc_lm:.3f} | {brier_lm:.3f} |")


def guardar_json(res, par, columnas, forma):
    if isinstance(res, ModeloSklearnLandmark):
        mdl = res.modelo
        variables = [c for c in columnas if c != "const"]
        betas = mdl.coef_ / res.escalador.scale_[None, :]
        interceptos = mdl.intercept_ - (betas * res.escalador.mean_[None, :]).sum(axis=1)
        coef = {CATEGORIAS[int(clase)]: {"const": float(interceptos[j]), **{
                    v: float(betas[j, i]) for i, v in enumerate(variables)}}
                for j, clase in enumerate(mdl.classes_)}
        metodo = "scikit-learn LogisticRegression L2 (alpha=0.1; C=10)"
    else:
        coef = {CATEGORIAS[j + 1]: {v: float(res.params.iloc[i, j]) for i, v in enumerate(columnas)}
                for j in range(res.params.shape[1])}
        metodo = "statsmodels MNLogit"
    json.dump({
        "modelo": "Super-landmarking en tiempo discreto: regresión logística multinomial "
                  "(riesgos competitivos), covariables congeladas en la visita t0",
        "metodo_ajuste": metodo,
        "regularizacion": ("L2 alpha=0.1; no se estiman EE/IC/p" if isinstance(res, ModeloSklearnLandmark)
                           else None),
        "dias_por_mes": DIAS_MES, "horizonte_max_meses": HMAX,
        "categorias": {str(k): v for k, v in CATEGORIAS.items()}, "referencia": "sin_evento",
        "variables": columnas, "coeficientes": coef,
        "forma_horizonte": forma,
        "terminos_horizonte": ({"s_3_6": "1 si 3 <= s <= 6", "s_7_12": "1 si s >= 7"}
                               if forma == "tramos" else {"s": "s (mes 1..12)", "s2": "s**2"}),
        "medianas_imputacion": par["medianas"], "moda_sexo_mujer": par["moda_sexo"],
        "indicadores_ausente": [f"{c}_ausente" for c in par["indicadores"]],
        "alias_indicadores": {f"{k}_ausente": f"{v}_ausente"
                              for k, v in par["alias_indicadores"].items()},
        "codificacion": {"vc_SVC": "1 si vc_tipo == 'SVC'",
                         "inicio_bulbar": "1 si inicio_bulbar == 'bulbar'",
                         "inicio_desconocido": "1 si inicio_bulbar == 'desconocido'",
                         "sexo_mujer": "1 mujer, 0 hombre",
                         "peso_pct_cambio": "% de cambio respecto a la primera medida (negativo = pérdida)",
                         "meses_desde_inicio": "(t0 - Onset_Delta) / 30.44"},
        "prediccion": "Para s = 1..12: p(s) = softmax(X(t0, s)·beta); "
                      "CIF_j(h) = sum_{s<=h} S(s-1)·p_j(s), S(s) = prod_{u<=s} p_0(u). "
                      "P(respiración antes o a la vez) = CIF_solo_vni + CIF_ambos.",
    }, open(RES / "modelo_coeficientes.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)


def escribir_metricas(metricas, ic, eleccion, forma, n_boot, tor, L, filas, afpm):
    sig = tor[(tor.p < 0.05) & ~tor.variable.str.endswith("_ausente")]
    txt = f"""# Métricas del modelo landmark (principal) frente al modelo mensual

Generado por `src/03_modelo_landmark.py`.

## Diseño
- **Modelo principal (landmark):** cada visita sin evento previo es un landmark t0; filas
  s = 1..12 meses con las covariables de t0 congeladas; regresión logística multinomial
  (0 sin evento, 1 solo gastrostomía, 2 solo VNI, 3 ambos, 4 muerte). Reloj: meses desde el
  inicio de síntomas + horizonte s (sin meses desde la entrada al ensayo).
  {len(L):,} landmarks de {L.subject_id.nunique():,} pacientes; {len(filas):,} filas landmark-mes.
- **Comparación (mensual):** modelo persona-mes con covariables actualizadas y mes desde la
  entrada, usado para predecir con covariables congeladas en t0.
- **Evaluación:** validación cruzada de 5 folds agrupada por paciente (semilla {SEMILLA}, mismos
  folds para los dos modelos); predicciones fuera de fold. Medianas de imputación aprendidas en
  cada train. AUC: casos = primer evento de esa causa en (t0, t0 + H]; controles = otro evento
  antes de H o seguimiento hasta H; censurados antes de H excluidos. IC 95 % por bootstrap de
  pacientes ({n_boot} réplicas). Calibración: deciles de riesgo frente a Aalen-Johansen;
  "error de calibración" = media ponderada de |predicho − observado| entre deciles. Para la
  primera visita se añaden AUC y Brier IPCW como análisis complementario: la curva de censura
  Kaplan–Meier se aprende en pacientes de train de cada fold, y los pesos 1/G(t) se truncaron a 20.
  Estos estimadores son puntuales y deben leerse junto con las métricas principales y la
  incidencia de Aalen–Johansen.

## Forma del horizonte (elegida por calibración en CV): **{forma}**
| Métrica | Tramos (1-2, 3-6, 7-12) | Lineal + cuadrático |
|---|---|---|
""" + "\n".join(f"| {i} | {r.tramos:.4f} | {r.cuadratico:.4f} |" for i, r in eleccion.iterrows()) + f"""

## Resultado principal: landmark = primera visita
{tabla_comparativa(metricas, ic, forma, "primera")}

Gráficos: `results/calibracion_landmark_primera.png` (landmark) y
`results/calibracion_modelo_mensual.png` (mensual con covariables congeladas).

## Complemento: landmark = todas las visitas (varias filas por paciente)
Cada paciente aporta una fila por visita anterior a su primer evento; el bootstrap remuestrea
pacientes, así que los IC tienen en cuenta esa dependencia.

{tabla_comparativa(metricas, ic, forma, "todas")}

Gráfico: `results/calibracion_landmark_todas.png`.

## Baseline externo AF-PM de Lizio et al. (6 meses)
Se aplicó la ecuación publicada sin reentrenarla (edad en años, subescala bulbar y FVC %); se
excluyeron landmarks sin FVC medida como FVC (no se sustituyó por SVC) o covariables completas.
El desenlace comparable es la primera gastrostomía o empate con VNI; VNI/muerte antes de 6 meses
cuentan como eventos competidores, el seguimiento censurado antes de 6 meses se excluye. Es una
comparación exploratoria entre cohortes y etiquetas distintas, no una validación clínica.

| Modelo | N con predictores (AUC/Brier evaluable) | Casos | AUC | Brier | Riesgo medio predicho / incidencia AJ | AUC super-landmark OOF | Brier super-landmark OOF |
|---|---:|---:|---:|---:|---:|---:|---:|
{afpm}

## Odds ratios del modelo final y asociaciones (si hay inferencia disponible)
Tabla completa en `results/odds_ratios.csv`; gráfico en `results/odds_ratios.png`. Los OR son
por mes de horizonte (odds de cada evento frente a seguir sin evento ese mes).

| Desenlace vs sin evento | Variable | Unidad | OR (IC 95 %) |
|---|---|---|---|
""" + "\n".join(f"| {r.desenlace_vs_sin_evento.replace('_', ' ')} | {r.variable} | {r.unidad} | "
                f"{r.OR:.2f} ({r.IC95_inf:.2f}–{r.IC95_sup:.2f}) |" for r in sig.itertuples()) + """

## Limitaciones
- El evento se fecha en la visita en que se detecta (retraso mediano ~20 días frente a
  "Gastrostomy tube insertion"); el último mes antes de la censura se observa solo en parte.
- La muerte cuenta como evento solo si ocurre <= 30 días tras la última visita (decisión 7);
  con 60 o 90 días habría más muertes (ver docs/comprobaciones_etiquetas.md).
- Gastrostomía y VNI son tratamientos recibidos, no necesidad clínica.
- Validación solo interna (PRO-ACT); falta la externa en ASSESS ALL ALS.
"""
    sens = RES / "sensibilidad_ventana_muerte.md"   # lo genera src/04_sensibilidad_ventana_muerte.py
    if sens.exists():
        txt += "\n" + sens.read_text(encoding="utf-8")
    if tor.p.notna().any():
        txt += "\n" + interpretacion_clinica(tor)
    else:
        txt += ("\n## Inferencia\n\nEl modelo final usó regularización L2; se informan OR puntuales, "
                "sin errores estándar agrupados, intervalos de confianza ni valores p.\n")
    (RES / "metricas.md").write_text(txt, encoding="utf-8")


def interpretacion_clinica(tor):
    def o(cat, var):
        r = tor[(tor.desenlace_vs_sin_evento == cat) & (tor.variable == var)].iloc[0]
        return (f"{r.OR:.2f}; IC 95 % {r.IC95_inf:.2f}–{r.IC95_sup:.2f}").replace(".", ",")
    return f"""## Interpretación clínica

**1. Cuando la función bulbar está conservada, lo primero suele ser la ventilación.** Cada punto
más en la subescala bulbar (habla, salivación, deglución; 0-12) reduce las odds de necesitar la
gastrostomía sin VNI ese mes (OR {o('solo_gastrostomia', 'bulbar')}) y, en cambio, las aumenta
ligeramente para la VNI sin gastrostomía (OR {o('solo_vni', 'bulbar')}). Es decir, a igualdad del
resto de factores, quien todavía traga y habla bien tiene más probabilidad de que su primer
tratamiento sea respiratorio que nutricional. Esto concuerda con lo descrito con el estadiaje de
King's: en la ELA de inicio espinal la afectación respiratoria (VNI) suele llegar antes que la
nutricional (gastrostomía), y en la de inicio bulbar ocurre al revés. Para el paciente, un valor
alto de "respiración antes o a la vez" es una señal para hablar pronto de la gastrostomía, antes de
que la función respiratoria haga el procedimiento más arriesgado.

**2. El inicio bulbar no "protege" de la muerte.** El OR del inicio bulbar para muerte es
bajo (OR {o('muerte', 'inicio_bulbar')}), pero esa "muerte" significa *morir sin haber recibido antes
gastrostomía ni VNI*. Los pacientes con inicio bulbar reciben antes la gastrostomía (OR
{o('solo_gastrostomia', 'inicio_bulbar')} para gastrostomía primero), así que salen antes del grupo
en riesgo por esa vía y les queda menos ocasión de morir "sin evento previo". Es un efecto de los
riesgos competitivos: el modelo describe qué ocurre primero, no el riesgo total de morir, que en la
ELA de inicio bulbar no es menor. Por eso los OR de una causa nunca deben leerse aislados: hay que
mirar las incidencias acumuladas de todas las causas a la vez.
"""


if __name__ == "__main__":
    main()

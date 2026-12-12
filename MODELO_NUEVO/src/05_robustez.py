#!/usr/bin/env python3
"""
05_robustez.py
Análisis de robustez del modelo landmark principal (03_modelo_landmark.py). Mismos folds y mismo
código de evaluación (casos/controles, Aalen-Johansen, bootstrap por paciente).

A. Sensibilidad solo gastrostomía (muestra_sensibilidad, todos los pacientes con ALSFRS):
   landmark con 3 salidas (0 sin evento, 1 gastrostomía, 2 muerte), sin la subescala
   respiratoria, con escala_original (0/1) y vni_basal. ΔFS en la escala original reescalado:
   (40 − ALSFRS_Total) / meses × 48/40 (aproximación).
B. Comparación con AF-PM de Lizio 2026 (sin reentrenar) para gastrostomía a 6 meses desde la
   primera visita.
C. AUC y calibración por subgrupos a 12 meses (primera visita).

Entrada: data/processed/{visitas,eventos,landmarks,predicciones_cv}.parquet,
         results/odds_ratios.csv, results/modelo_coeficientes.json
Salida:  results/robustez.md, results/odds_ratios_sensibilidad.csv,
         results/robustez_or_sensibilidad.png, results/robustez_lizio_calibracion.png,
         results/robustez_subgrupos.png
"""
import importlib.util
import json
import time
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_FINAL/
PROC = RAIZ / "data/processed"
RES = RAIZ / "results"


def cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / "src" / archivo)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tl = cargar("tabla_landmarks", "02_tabla_landmarks.py")
lm = cargar("modelo_landmark", "03_modelo_landmark.py")
mens = lm.mens
SEMILLA, N_FOLDS, HMAX = lm.SEMILLA, lm.N_FOLDS, lm.HMAX
N_BOOT = 500
UMBRAL_CALIB_PP = 5.0
MIN_EVENTOS_IND = 5   # eventos mínimos de cada tipo entre los ausentes para crear indicador
LIZIO = {"intercepto": 3.324, "edad": 0.073, "bulbar": -0.694, "fvc": -0.032}
CITA_LIZIO = ("Lizio A, Lops J, Farè M, Pezzera S, Piras R, Sideri R, Tornabene D, Lunetta C, "
              "Diamanti L, Sansone VA, Cerri F. Development and validation of predictive models for "
              "6-month gastrostomy timing in amyotrophic lateral sclerosis. BMJ Neurol Open. "
              "2026;8:e001336. doi:10.1136/bmjno-2025-001336.")

CONT_S = {k: v for k, v in lm.CONTINUAS.items() if k != "respiratoria"}
BIN_S = {"sexo_mujer": "mujer vs hombre", "vc_SVC": "capacidad vital con SVC vs FVC",
         "inicio_bulbar": "inicio bulbar vs no bulbar",
         "inicio_desconocido": "inicio desconocido vs no bulbar",
         "escala_original": "ALSFRS original (sin ítems R) vs ALSFRS-R; también = VNI basal no observada",
         "vni_basal": "VNI en la primera visita (0 si no observada)"}
CAT_S = {0: "sin_evento", 1: "gastrostomia", 2: "muerte"}


# --------------------------------------------------------------------------- #
# Utilidades genéricas (modelo de k categorías)
# --------------------------------------------------------------------------- #
def aprender_s(Ltr, forma):
    par = {"forma_horizonte": forma,
           "medianas": {c: float(Ltr[c].median()) for c in CONT_S},
           "moda_sexo": float(Ltr.sexo_mujer.mode().iloc[0])}
    # Como en 03 (>= 1 % de ausentes), y además, para evitar separación con la escala original:
    # >= 5 landmarks con cada tipo de evento entre los ausentes (bulbar ausente: 1 gastrostomía,
    # 0 muertes) y fusión de indicadores que coinciden en > 98 % (dfs ~ meses desde el inicio).
    ind = []
    cod = Ltr.cod.to_numpy()
    for c in CONT_S:
        m = Ltr[c].isna().to_numpy()
        if m.mean() < lm.MIN_AUSENTE or min(((cod == j) & m).sum() for j in (1, 2)) < MIN_EVENTOS_IND:
            continue
        if not any((Ltr[k].isna().to_numpy() == m).mean() > 0.98 for k in ind):
            ind.append(c)
    par["indicadores"] = ind
    return par


def disenar_s(df, par, s):
    X = pd.DataFrame(index=df.index)
    X["const"] = 1.0
    for c in par["indicadores"]:
        X[f"{c}_ausente"] = df[c].isna().astype(float).to_numpy()
    for c in CONT_S:
        X[c] = df[c].fillna(par["medianas"][c]).astype(float).to_numpy()
    X["sexo_mujer"] = df.sexo_mujer.fillna(par["moda_sexo"]).astype(float).to_numpy()
    X["vc_SVC"] = (df.vc_tipo == "SVC").astype(float).to_numpy()
    X["inicio_bulbar"] = (df.inicio_bulbar == "bulbar").astype(float).to_numpy()
    X["inicio_desconocido"] = (df.inicio_bulbar == "desconocido").astype(float).to_numpy()
    X["escala_original"] = df.escala_original.astype(float).to_numpy()
    X["vni_basal"] = df.vni_basal.fillna(0).astype(float).to_numpy()
    for k, v in lm.terminos_horizonte(s, par["forma_horizonte"]).items():
        X[k] = v
    return X


def ajustar_g(filas, par, agrupado=False):
    X = disenar_s(filas, par, filas.s.to_numpy())
    kw = ({"cov_type": "cluster", "cov_kwds": {"groups": filas.subject_id.to_numpy()}}
          if agrupado else {})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = sm.MNLogit(filas.y.to_numpy(), X).fit(method="newton", maxiter=200, disp=False, **kw)
    if not res.mle_retvals.get("converged"):
        raise SystemExit("MNLogit de sensibilidad no convergió")
    return res, list(X.columns)


def predecir_g(res, par, L, ncat):
    n = len(L)
    cif, acum, S = np.zeros((n, HMAX, ncat)), np.zeros((n, ncat)), np.ones(n)
    for s in range(1, HMAX + 1):
        p = np.asarray(res.predict(disenar_s(L, par, np.full(n, s))))
        acum[:, 1:] += S[:, None] * p[:, 1:]
        S = S * p[:, 0]
        acum[:, 0] = S
        cif[:, s - 1] = acum
    return cif


def boot_auc(items, n_pac, n_boot, rng):
    """items: {clave: (y_bool, score, idx_paciente)} -> {clave: array de AUC bootstrap}.
    Todas las claves usan las MISMAS réplicas (permite diferencias pareadas)."""
    vals = {k: np.full(n_boot, np.nan) for k in items}
    for b in range(n_boot):
        w_pac = np.bincount(rng.integers(0, n_pac, n_pac), minlength=n_pac)
        for k, (y, sc, ix) in items.items():
            w = w_pac[ix]
            ok = w > 0
            if y[ok].any() and (~y[ok]).any():
                vals[k][b] = roc_auc_score(y[ok], sc[ok], sample_weight=w[ok])
    return vals


def ic(v):
    return np.nanpercentile(v, 2.5), np.nanpercentile(v, 97.5)


def metricas_causa(L, score, H, cods):
    """AUC, casos, controles, predicho medio y observado (AJ) para una causa."""
    caso, ctrl = lm.casos_controles(L, H, cods)
    m = caso | ctrl
    auc = roc_auc_score(caso[m], score[m]) if caso[m].any() and (~caso[m]).any() else np.nan
    obs = mens.aj_cif(L.s_evento.to_numpy(), L.cod.to_numpy(), cods, H)
    return {"AUC": auc, "casos": int(caso.sum()), "controles": int(ctrl.sum()), "n": len(L),
            "pred": float(score.mean()), "obs": obs}, caso, m


def f_auc(r, lo, hi):
    return "—" if np.isnan(r) else f"{r:.3f} [{lo:.3f}–{hi:.3f}]"


def f_pct(x):
    return f"{100 * x:.1f} %"


# --------------------------------------------------------------------------- #
# Datos comunes
# --------------------------------------------------------------------------- #
def cargar_principal():
    filas = pd.read_parquet(PROC / "landmarks.parquet")
    L = filas.drop_duplicates("landmark_id").drop(columns=["s", "y"]).reset_index(drop=True)
    pred = pd.read_parquet(PROC / "predicciones_cv.parquet")
    L = L.merge(pred.drop(columns=["subject_id", "t0", "primera_visita"]), on="landmark_id")
    ids = np.sort(L.subject_id.unique())
    perm = np.random.default_rng(SEMILLA).permutation(ids)
    fold_de = pd.Series(np.arange(len(perm)) % N_FOLDS, index=perm)
    assert (L.subject_id.map(fold_de) == L.fold).all(), "folds distintos a los de 03"
    return L, fold_de


# --------------------------------------------------------------------------- #
# A. Sensibilidad solo gastrostomía
# --------------------------------------------------------------------------- #
def parte_a(L_main, fold_main, forma, rng):
    t = time.time()
    vis = pd.read_parquet(PROC / "visitas.parquet")
    ev = pd.read_parquet(PROC / "eventos.parquet")
    ev = ev[ev.muestra_sensibilidad].copy()
    vis = vis[vis.muestra_sensibilidad].copy()
    ev["primer_evento_cod"] = ev.sens_evento.map({"censurado": 0, "gastrostomia": 1, "muerte": 2})
    ev["dia_evento"] = ev.sens_dia_evento

    vis["escala_original"] = (vis.es_alsfrs_r == 0).astype(float)
    orig = vis.escala_original == 1
    reesc = (40 - vis.ALSFRS_Total) / vis.meses_desde_inicio * 48 / 40
    # No plausible -> NaN (con indicador): total fuera de 0-40, < 1 mes desde el inicio
    # (ΔFS explota; con ALSFRS-R el mínimo es 1,8 meses) o por encima del máximo con ALSFRS-R.
    max_r = vis.loc[~orig, "dfs"].max()
    con_valor = orig & vis.ALSFRS_Total.notna() & (vis.meses_desde_inicio > 0)
    plausible = (vis.ALSFRS_Total.between(0, 40) & (vis.meses_desde_inicio >= 1) & (reesc <= max_r))
    reesc = reesc.where(plausible)
    n_dfs_descartados = int((con_valor & reesc.isna()).sum())
    vis["dfs"] = vis.dfs.where(~orig, reesc)
    coinc = ((vis.es_alsfrs_r == 0) == (vis.vni_basal_observada == 0)).mean()

    tl.COVARIABLES = tl.COVARIABLES + ["escala_original", "vni_basal", "vni_basal_observada"]
    L, filas = tl.construir(vis, ev)

    # Folds: los pacientes de la muestra principal conservan su fold; los nuevos, permutación
    # con la misma semilla repartida en 5 folds.
    nuevos = np.sort(np.setdiff1d(L.subject_id.unique(), fold_main.index))
    perm = np.random.default_rng(SEMILLA).permutation(nuevos)
    fold_de = pd.concat([fold_main, pd.Series(np.arange(len(perm)) % N_FOLDS, index=perm)])
    L["fold"] = L.subject_id.map(fold_de).to_numpy()
    filas["fold"] = filas.subject_id.map(fold_de).to_numpy()

    oof = np.zeros((len(L), HMAX, 3))
    for f in range(N_FOLDS):
        te = (L.fold == f).to_numpy()
        par = aprender_s(L[~te], forma)
        res, _ = ajustar_g(filas[filas.fold != f], par)
        oof[te] = predecir_g(res, par, L[te], 3)
    t_cv = time.time() - t

    # Modelo final con EE agrupados
    par = aprender_s(L, forma)
    res, cols = ajustar_g(filas, par, agrupado=True)
    tor = []
    for j in (1, 2):
        for i, v in enumerate(cols):
            if v == "const":
                continue
            u = CONT_S[v][0] if v in CONT_S else 1
            txt = CONT_S[v][1] if v in CONT_S else BIN_S.get(v, "")
            b, se = res.params.iloc[i, j - 1], res.bse.iloc[i, j - 1]
            lo, hi = sorted([np.exp((b - 1.96 * se) * u), np.exp((b + 1.96 * se) * u)])
            tor.append({"desenlace_vs_sin_evento": CAT_S[j], "variable": v, "unidad": txt,
                        "OR": np.exp(b * u), "IC95_inf": lo, "IC95_sup": hi,
                        "p": res.pvalues.iloc[i, j - 1]})
    tor = pd.DataFrame(tor)
    tor.to_csv(RES / "odds_ratios_sensibilidad.csv", index=False, float_format="%.4g")

    # Evaluación: primera visita; sensibilidad (todos y solo pacientes de la muestra principal)
    # frente al principal (gastrostomía = solo gastrostomía + ambos)
    prim = (L.primera_visita == 1).to_numpy()
    Ls, cs = L[prim].reset_index(drop=True), oof[prim]
    en_main = Ls.subject_id.isin(fold_main.index).to_numpy()
    Lm = L_main[L_main.primera_visita == 1].reset_index(drop=True)
    conjuntos = {
        "Principal (5 salidas; muestra principal)":
            (Lm, {"gastrostomía": ([1, 3], lambda H: Lm[f"cif_solo_gastrostomia_{H}m"] + Lm[f"cif_ambos_{H}m"]),
                  "muerte": ([4], lambda H: Lm[f"cif_muerte_{H}m"])}),
        "Sensibilidad (3 salidas; todos)":
            (Ls, {"gastrostomía": ([1], lambda H: cs[:, H - 1, 1]),
                  "muerte": ([2], lambda H: cs[:, H - 1, 2])}),
        "Sensibilidad (3 salidas; solo pacientes de la muestra principal)":
            (Ls[en_main].reset_index(drop=True),
             {"gastrostomía": ([1], lambda H: cs[en_main, H - 1, 1]),
              "muerte": ([2], lambda H: cs[en_main, H - 1, 2])}),
    }
    filas_t = []
    for nombre, (Lc, causas) in conjuntos.items():
        pac, idx = np.unique(Lc.subject_id.to_numpy(), return_inverse=True)
        items, res_c = {}, {}
        for H in (6, 12):
            for causa, (cods, fs) in causas.items():
                sc = np.asarray(fs(H), dtype=float)
                r, caso, m = metricas_causa(Lc, sc, H, cods)
                items[(H, causa)] = (caso[m], sc[m], idx[m])
                res_c[(H, causa)] = r
        bs = boot_auc(items, len(pac), N_BOOT, rng)
        for (H, causa), r in res_c.items():
            filas_t.append({"modelo": nombre, "H": H, "causa": causa, **r,
                            "ic": ic(bs[(H, causa)])})
    tabla = pd.DataFrame(filas_t)
    info = {"pacientes": L.subject_id.nunique(), "landmarks": len(L), "filas": len(filas),
            "escala_original_pac": int(L.drop_duplicates("subject_id").escala_original.sum()),
            "coincidencia": coinc, "nuevos": len(nuevos), "t": time.time() - t, "t_cv": t_cv,
            "dfs_descartados": n_dfs_descartados, "dfs_max_r": float(max_r),
            "eventos": ev.sens_evento.value_counts().to_dict()}
    return tabla, tor, info


def grafico_or_sens(tor_s, tor_m, ruta):
    vars_ = ["bulbar", "peso_pct_cambio", "dfs", "edad"]
    series = [("Sensibilidad: gastrostomía", tor_s, "gastrostomia", "#2b6cb0"),
              ("Principal: solo gastrostomía", tor_m, "solo_gastrostomia", "#9f7aea"),
              ("Principal: ambos", tor_m, "ambos", "#d69e2e"),
              ("Sensibilidad: muerte", tor_s, "muerte", "#c53030"),
              ("Principal: muerte", tor_m, "muerte", "#ed8936")]
    fig, ax = plt.subplots(figsize=(8, 5))
    for k, (et, t, cat, col) in enumerate(series):
        t = t[t.desenlace_vs_sin_evento == cat].set_index("variable").loc[vars_]
        y = np.arange(len(vars_))[::-1] + 0.15 * (2 - k)
        ax.errorbar(t.OR, y, xerr=[t.OR - t.IC95_inf, t.IC95_sup - t.OR], fmt="o", ms=4,
                    capsize=2, color=col, label=et)
    ax.axvline(1, color="#999999", ls="--", lw=1)
    ax.set_xscale("log")
    ax.set_yticks(np.arange(len(vars_))[::-1],
                  ["bulbar (+1 punto)", "peso (5 % de pérdida)", "ΔFS (+0,5/mes)", "edad (+10 años)"])
    ax.set_xlabel("Odds ratio (IC 95 %), por mes de horizonte")
    ax.legend(fontsize=8, loc="lower right")
    ax.set_title("Odds ratios: modelo de sensibilidad (todos) frente al principal")
    fig.tight_layout()
    fig.savefig(ruta, dpi=120)
    plt.close(fig)


# --------------------------------------------------------------------------- #
# B. Lizio 2026 (AF-PM)
# --------------------------------------------------------------------------- #
def parte_b(L_main, rng):
    Lp = L_main[L_main.primera_visita == 1].reset_index(drop=True)
    Lp["p_lizio"] = 1 / (1 + np.exp(-(LIZIO["intercepto"] + LIZIO["edad"] * Lp.edad +
                                       LIZIO["bulbar"] * Lp.bulbar + LIZIO["fvc"] * Lp.vc)))
    Lp["p_nuestro"] = Lp.cif_solo_gastrostomia_6m + Lp.cif_ambos_6m
    completo = Lp[["edad", "bulbar", "vc"]].notna().all(axis=1)
    excl = {"sin edad": int(Lp.edad.isna().sum()),
            "sin capacidad vital (con edad)": int((Lp.edad.notna() & Lp.vc.isna()).sum())}
    grupos = {"FVC%": Lp[completo & (Lp.vc_tipo == "FVC")].reset_index(drop=True),
              "SVC% en lugar de FVC%": Lp[completo & (Lp.vc_tipo == "SVC")].reset_index(drop=True)}
    out, calib = [], {}
    for g, Lg in grupos.items():
        pac, idx = np.unique(Lg.subject_id.to_numpy(), return_inverse=True)
        items, rr = {}, {}
        for mod in ["p_lizio", "p_nuestro"]:
            sc = Lg[mod].to_numpy()
            r, caso, m = metricas_causa(Lg, sc, 6, [1, 3])
            items[mod] = (caso[m], sc[m], idx[m])
            # Brier (idea de Thorin) en los evaluables a 6 meses (casos y controles conocidos)
            r["brier"] = float(np.mean((sc[m] - caso[m].astype(float)) ** 2))
            rr[mod] = r
            dec = pd.qcut(pd.Series(sc).rank(method="first"), 10, labels=False).to_numpy()
            calib[(g, mod)] = np.array([(sc[dec == d].mean(),
                                         mens.aj_cif(Lg.s_evento.to_numpy()[dec == d],
                                                     Lg.cod.to_numpy()[dec == d], [1, 3], 6))
                                        for d in range(10)])
        bs = boot_auc(items, len(pac), N_BOOT, rng)
        dif = bs["p_nuestro"] - bs["p_lizio"]
        for mod, nombre in [("p_lizio", "Lizio AF-PM (sin reentrenar)"),
                            ("p_nuestro", "Nuestro modelo landmark (CV)")]:
            r = rr[mod]
            out.append({"grupo": g, "modelo": nombre, **r, "ic": ic(bs[mod]),
                        "ici": float(np.mean(np.abs(calib[(g, mod)][:, 0] - calib[(g, mod)][:, 1]))),
                        "dif": (np.nanmean(dif), *ic(dif)),
                        "prev_casos": r["casos"] / (r["casos"] + r["controles"])})
    return pd.DataFrame(out), calib, excl


def grafico_lizio(calib, ruta):
    grupos = sorted({g for g, _ in calib})
    fig, axes = plt.subplots(1, len(grupos), figsize=(6 * len(grupos), 5))
    for ax, g in zip(np.atleast_1d(axes), grupos):
        lim = max(max(calib[(g, m)].max() for m in ["p_lizio", "p_nuestro"]) * 1.05, 0.1)
        ax.plot([0, lim], [0, lim], color="#999999", ls="--", lw=1)
        for m, et, col in [("p_lizio", "Lizio AF-PM", "#c53030"),
                           ("p_nuestro", "Nuestro modelo", "#2b6cb0")]:
            ax.plot(calib[(g, m)][:, 0], calib[(g, m)][:, 1], "o-", ms=4, color=col, label=et)
        ax.set_xlim(0, lim); ax.set_ylim(0, lim)
        ax.set_title(f"Gastrostomía a 6 meses · {g}")
        ax.set_xlabel("Riesgo predicho (media del decil)")
        ax.set_ylabel("Incidencia observada (Aalen-Johansen)")
        ax.legend()
    fig.tight_layout()
    fig.savefig(ruta, dpi=120)
    plt.close(fig)


# --------------------------------------------------------------------------- #
# C. Subgrupos
# --------------------------------------------------------------------------- #
def parte_c(L_main, rng):
    Lp = L_main[L_main.primera_visita == 1].reset_index(drop=True)
    H = 12
    causas = {"solo gastrostomía": ([1], Lp[f"cif_solo_gastrostomia_{H}m"].to_numpy()),
              "solo VNI": ([2], Lp[f"cif_solo_vni_{H}m"].to_numpy()),
              "respiración antes o a la vez": ([2, 3], Lp[f"p_respiracion_antes_o_a_la_vez_{H}m"].to_numpy())}
    t1, t2 = Lp.dfs.quantile([1 / 3, 2 / 3])
    sub = {
        ("Inicio", "bulbar"): Lp.inicio_bulbar == "bulbar",
        ("Inicio", "no bulbar"): Lp.inicio_bulbar == "no_bulbar",
        ("Inicio", "desconocido"): Lp.inicio_bulbar == "desconocido",
        ("ΔFS", f"lento (< {t1:.2f})"): Lp.dfs < t1,
        ("ΔFS", f"intermedio ({t1:.2f}–{t2:.2f})"): (Lp.dfs >= t1) & (Lp.dfs < t2),
        ("ΔFS", f"rápido (>= {t2:.2f})"): Lp.dfs >= t2,
        ("ΔFS", "ausente"): Lp.dfs.isna(),
        ("Sexo", "mujer"): Lp.sexo_mujer == 1,
        ("Sexo", "hombre"): Lp.sexo_mujer == 0,
        ("Edad", "< 60"): Lp.edad < 60,
        ("Edad", ">= 60"): Lp.edad >= 60,
        ("Edad", "ausente"): Lp.edad.isna(),
        ("Capacidad vital", "FVC"): Lp.vc_tipo == "FVC",
        ("Capacidad vital", "SVC"): Lp.vc_tipo == "SVC",
        ("Capacidad vital", "ausente"): Lp.vc.isna(),
    }
    filas = []
    for (var, nivel), mask in sub.items():
        Lg = Lp[mask.to_numpy()].reset_index(drop=True)
        pac, idx = np.unique(Lg.subject_id.to_numpy(), return_inverse=True)
        items, rr = {}, {}
        for causa, (cods, sc_all) in causas.items():
            sc = sc_all[mask.to_numpy()]
            r, caso, m = metricas_causa(Lg, sc, H, cods)
            rr[causa] = r
            if r["casos"] >= 10:
                items[causa] = (caso[m], sc[m], idx[m])
        bs = boot_auc(items, len(pac), N_BOOT, rng) if items else {}
        for causa, r in rr.items():
            if r["casos"] < 10:
                r["AUC"] = np.nan
            filas.append({"variable": var, "subgrupo": nivel, "causa": causa, **r,
                          "ic": ic(bs[causa]) if causa in bs else (np.nan, np.nan),
                          "dif_pp": 100 * (r["pred"] - r["obs"])})
    return pd.DataFrame(filas)


def grafico_subgrupos(sg, ruta):
    causas = list(dict.fromkeys(sg.causa))
    etiquetas = list(dict.fromkeys(sg.variable + ": " + sg.subgrupo))
    fig, axes = plt.subplots(1, len(causas), figsize=(5 * len(causas), 0.35 * len(etiquetas) + 1.8),
                             sharey=True)
    y = np.arange(len(etiquetas))[::-1]
    for ax, c in zip(axes, causas):
        t = sg[sg.causa == c]
        ax.scatter(100 * t.obs, y, color="#2b6cb0", label="Observado (AJ)", zorder=3)
        ax.scatter(100 * t.pred, y, color="#c53030", marker="x", label="Predicho", zorder=3)
        for yi, (o, p) in zip(y, zip(t.obs, t.pred)):
            ax.plot([100 * o, 100 * p], [yi, yi], color="#cccccc", zorder=1)
        ax.set_title(f"{c} · 12 meses")
        ax.set_xlabel("Incidencia acumulada (%)")
        ax.set_yticks(y, etiquetas)
    axes[0].legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(ruta, dpi=120)
    plt.close(fig)


# --------------------------------------------------------------------------- #
# Informe
# --------------------------------------------------------------------------- #
def informe(tab_a, tor_s, tor_m, info_a, tab_b, excl_b, sg, tiempos):
    L = []
    L += ["# Robustez del modelo landmark", "",
          "Generado por `src/05_robustez.py`. Mismos folds (5, por paciente, semilla 42) y mismo "
          "código de evaluación que `03_modelo_landmark.py`: casos = primer evento de la causa "
          "dentro del horizonte; controles = otro evento antes o seguimiento hasta el horizonte; "
          "censurados antes del horizonte excluidos; observado = Aalen-Johansen; IC 95 % por "
          f"bootstrap de pacientes ({N_BOOT} réplicas). Landmark = primera visita.", ""]

    # A
    ev = info_a["eventos"]
    L += ["## A. Sensibilidad solo gastrostomía (todos los pacientes con ALSFRS)",
          f"- Muestra de sensibilidad: {info_a['pacientes']:,} pacientes "
          f"({info_a['escala_original_pac']:,} solo con ALSFRS original), {info_a['landmarks']:,} "
          f"landmarks, {info_a['filas']:,} filas landmark-mes. Primer evento: gastrostomía "
          f"{ev.get('gastrostomia', 0):,}, muerte {ev.get('muerte', 0):,}, censurados "
          f"{ev.get('censurado', 0):,} (la VNI no es evento).",
          "- Modelo landmark con 3 salidas (0 sin evento, 1 gastrostomía, 2 muerte) y los mismos "
          "predictores que el principal salvo la subescala respiratoria (no existe en el ALSFRS "
          "original), más `escala_original` (0/1) y `vni_basal`.",
          f"- `escala_original` coincide con \"VNI basal no observada\" en el "
          f"{100 * info_a['coincidencia']:.2f} % de las visitas (cada paciente usa una sola escala), "
          "así que un único indicador cubre ambos; `vni_basal` se imputa a 0 cuando no se observa.",
          "- **ΔFS en la escala original: aproximación.** (40 − ALSFRS_Total) / meses desde el inicio "
          "× 48/40, para ponerlo en la escala de 48 puntos. Las dos escalas no son equivalentes "
          "ítem a ítem (el ALSFRS original tiene un único ítem respiratorio), así que el ΔFS "
          "reescalado es solo comparable de forma aproximada; `escala_original` absorbe la "
          "diferencia media. Se consideran no plausibles (NaN + indicador) los valores con "
          "ALSFRS_Total fuera de 0-40, con menos de 1 mes desde el inicio de síntomas (el ΔFS se "
          f"dispara: hasta 73 puntos/mes) o por encima del máximo observado con ALSFRS-R "
          f"({info_a['dfs_max_r']:.2f}): {info_a['dfs_descartados']:,} visitas.",
          f"- Folds: los pacientes de la muestra principal conservan su fold; los "
          f"{info_a['nuevos']:,} nuevos se reparten con la misma semilla.", "",
          "### Discriminación y calibración (primera visita)",
          "| Modelo | Horizonte | Causa | n | Casos / controles | AUC [IC 95 %] | Predicho / observado |",
          "|---|---|---|---|---|---|---|"]
    for r in tab_a.itertuples():
        L.append(f"| {r.modelo} | {r.H} m | {r.causa} | {r.n:,} | {r.casos} / {r.controles} | "
                 f"{f_auc(r.AUC, *r.ic)} | {f_pct(r.pred)} / {f_pct(r.obs)} |")
    L += ["", "En el modelo principal, gastrostomía = solo gastrostomía + ambos.", "",
          "### Odds ratios (por mes de horizonte; EE agrupados por paciente)",
          "| Variable | Sensibilidad: gastrostomía | Principal: solo gastrostomía | Principal: ambos | "
          "Sensibilidad: muerte | Principal: muerte |", "|---|---|---|---|---|---|"]

    def o(t, cat, v):
        r = t[(t.desenlace_vs_sin_evento == cat) & (t.variable == v)]
        if r.empty:
            return "—"
        r = r.iloc[0]
        return f"{r.OR:.2f} ({r.IC95_inf:.2f}–{r.IC95_sup:.2f})"

    for v, et in [("bulbar", "Bulbar (+1 punto)"), ("peso_pct_cambio", "Peso (5 % de pérdida)"),
                  ("dfs", "ΔFS (+0,5 puntos/mes)"), ("edad", "Edad (+10 años)")]:
        L.append(f"| {et} | {o(tor_s, 'gastrostomia', v)} | {o(tor_m, 'solo_gastrostomia', v)} | "
                 f"{o(tor_m, 'ambos', v)} | {o(tor_s, 'muerte', v)} | {o(tor_m, 'muerte', v)} |")
    L += [f"| ALSFRS original (vs R) | {o(tor_s, 'gastrostomia', 'escala_original')} | — | — | "
          f"{o(tor_s, 'muerte', 'escala_original')} | — |",
          f"| VNI basal | {o(tor_s, 'gastrostomia', 'vni_basal')} | — | — | "
          f"{o(tor_s, 'muerte', 'vni_basal')} | — |",
          "", "Tabla completa: `results/odds_ratios_sensibilidad.csv`. Gráfico: "
          "`results/robustez_or_sensibilidad.png`.", ""]

    # B
    L += ["## B. Comparación con Lizio 2026 (AF-PM), gastrostomía a 6 meses",
          f"Referencia: {CITA_LIZIO}", "",
          "AF-PM: logit(p) = 3,324 + 0,073·edad − 0,694·bulbar − 0,032·FVC%, aplicado sin "
          "reentrenar en la primera visita de la muestra principal. Desenlace: solo gastrostomía "
          "o ambos en 6 meses. Nuestro modelo: predicción fuera de fold (CV). Mismos pacientes y "
          "mismas réplicas bootstrap para los dos modelos (diferencia pareada).",
          f"- No aplicable (faltan variables): {excl_b['sin edad']:,} sin edad; "
          f"{excl_b['sin capacidad vital (con edad)']:,} sin capacidad vital.",
          "- Los pacientes con solo SVC se analizan aparte, sustituyendo FVC% por SVC% (la fórmula "
          "está hecha con FVC).", "",
          "| Grupo | Modelo | n | Casos / controles (% casos) | AUC [IC 95 %] | Brier | Predicho / observado | Error de calibración (deciles) |",
          "|---|---|---|---|---|---|---|---|"]
    for r in tab_b.itertuples():
        L.append(f"| {r.grupo} | {r.modelo} | {r.n:,} | {r.casos} / {r.controles} "
                 f"({100 * r.prev_casos:.1f} %) | {f_auc(r.AUC, *r.ic)} | {r.brier:.3f} | {f_pct(r.pred)} / "
                 f"{f_pct(r.obs)} | {100 * r.ici:.1f} pp |")
    L.append("")
    for g in tab_b.grupo.unique():
        d = tab_b[tab_b.grupo == g].iloc[0].dif
        L.append(f"- {g}: diferencia de AUC (nuestro − Lizio) = {d[0]:+.3f} "
                 f"[IC 95 % {d[1]:+.3f} a {d[2]:+.3f}].")
    L += ["", "Gráfico: `results/robustez_lizio_calibracion.png`.", "",
          "**Por qué difieren.** AF-PM predice una probabilidad binaria de gastrostomía a 6 meses "
          "y se desarrolló en una cohorte clínica italiana con un 52 % de eventos, pacientes en "
          "fases más avanzadas y una indicación de gastrostomía decidida en consulta. En PRO-ACT "
          "(ensayos clínicos, pacientes más leves al entrar) la gastrostomía a 6 meses es mucho "
          "menos frecuente, así que el intercepto de AF-PM está pensado para un riesgo basal mucho "
          "más alto y sus probabilidades salen sobreestimadas aunque ordene bien a los pacientes. "
          "Además AF-PM no tiene en cuenta los riesgos competitivos (VNI o muerte antes) y usa solo "
          "3 variables, mientras que el nuestro se ajustó en esta población. La comparación justa "
          "para la discriminación es el AUC; la calibración de AF-PM aquí refleja sobre todo la "
          "diferencia de población, no un error de la fórmula.", ""]

    # C
    L += ["## C. Discriminación y calibración por subgrupos (12 meses, primera visita)",
          f"Se marcan con ⚠ los subgrupos con |predicho − observado| > {UMBRAL_CALIB_PP:.0f} puntos. "
          "AUC solo con >= 10 casos. Terciles de ΔFS calculados en la primera visita de la "
          "muestra principal.", "",
          "| Variable | Subgrupo | Causa | n | Casos | AUC [IC 95 %] | Predicho / observado | Diferencia |",
          "|---|---|---|---|---|---|---|---|"]
    for r in sg.itertuples():
        marca = " ⚠" if abs(r.dif_pp) > UMBRAL_CALIB_PP else ""
        L.append(f"| {r.variable} | {r.subgrupo} | {r.causa} | {r.n:,} | {r.casos} | "
                 f"{f_auc(r.AUC, *r.ic)} | {f_pct(r.pred)} / {f_pct(r.obs)} | "
                 f"{r.dif_pp:+.1f} pp{marca} |")
    malos = sg[sg.dif_pp.abs() > UMBRAL_CALIB_PP]
    L += ["", "Gráfico: `results/robustez_subgrupos.png`.", "",
          "**Subgrupos con error de calibración > 5 puntos:** " +
          ("ninguno." if malos.empty else "; ".join(
              f"{r.variable} {r.subgrupo} · {r.causa} ({r.dif_pp:+.1f} pp)" for r in malos.itertuples())),
          ""]
    L += ["## Tiempos", "| Paso | Segundos |", "|---|---|"] + \
         [f"| {k} | {v:.0f} |" for k, v in tiempos.items()] + [""]
    L += [conclusion(tab_a, tor_s, tor_m, tab_b, sg)]
    return "\n".join(L)


def conclusion(tab_a, tor_s, tor_m, tab_b, sg):
    def a(modelo, H, causa):
        return tab_a[(tab_a.modelo.str.startswith(modelo)) & (tab_a.H == H) &
                     (tab_a.causa == causa)].iloc[0]

    def orv(t, cat, v):
        return t[(t.desenlace_vs_sin_evento == cat) & (t.variable == v)].iloc[0].OR

    p12 = a("Principal", 12, "gastrostomía")
    s12 = a("Sensibilidad (3 salidas; solo", 12, "gastrostomía")
    s6 = a("Sensibilidad (3 salidas; solo", 6, "gastrostomía")
    fvc_l = tab_b[(tab_b.grupo == "FVC%") & tab_b.modelo.str.startswith("Lizio")].iloc[0]
    fvc_n = tab_b[(tab_b.grupo == "FVC%") & tab_b.modelo.str.startswith("Nuestro")].iloc[0]
    svc_n = tab_b[(tab_b.grupo != "FVC%") & tab_b.modelo.str.startswith("Nuestro")].iloc[0]
    peor = sg.loc[sg.dif_pp.abs().idxmax()]
    vni = sg[sg.causa == "solo VNI"].dropna(subset=["AUC"])
    gas = sg[sg.causa == "solo gastrostomía"].dropna(subset=["AUC"])
    malos = sg[sg.dif_pp.abs() > UMBRAL_CALIB_PP]
    return f"""## Conclusión (en lenguaje sencillo)

**1. Los resultados no dependen de quedarnos solo con los pacientes que tienen la escala
revisada.** Al repetir el modelo con todos los pacientes (también los que solo tienen la escala
antigua, sin preguntas de respiración), los factores que acercan la gastrostomía son los mismos y
con una fuerza muy parecida: cada punto más en la parte bulbar baja el riesgo (OR
{orv(tor_s, 'gastrostomia', 'bulbar'):.2f} frente a {orv(tor_m, 'solo_gastrostomia', 'bulbar'):.2f}),
y perder peso, empeorar deprisa (ΔFS) y la edad lo suben (pérdida de peso
{orv(tor_s, 'gastrostomia', 'peso_pct_cambio'):.2f} frente a
{orv(tor_m, 'solo_gastrostomia', 'peso_pct_cambio'):.2f}; ΔFS
{orv(tor_s, 'gastrostomia', 'dfs'):.2f} frente a {orv(tor_m, 'solo_gastrostomia', 'dfs'):.2f};
edad {orv(tor_s, 'gastrostomia', 'edad'):.2f} frente a {orv(tor_m, 'solo_gastrostomia', 'edad'):.2f}).
En los mismos pacientes la capacidad de distinguir quién recibirá gastrostomía en 12 meses es
similar (AUC {s12.AUC:.2f} frente a {p12.AUC:.2f}). Ojo: en este análisis la gastrostomía cuenta
aunque antes haya habido VNI, así que es un desenlace algo distinto y más frecuente; y el ΔFS de
la escala antigua es una aproximación. A 6 meses este modelo simplificado sobreestima un poco
la gastrostomía en esos pacientes ({100 * s6.pred:.1f} % predicho frente a {100 * s6.obs:.1f} %).

**2. Frente a la fórmula de Lizio 2026, nuestro modelo ordena a los pacientes igual de bien, pero
acierta mucho mejor la cifra.** Con FVC, los dos distinguen parecido quién recibirá gastrostomía
en 6 meses (AUC {fvc_l.AUC:.2f} Lizio, {fvc_n.AUC:.2f} nuestro; diferencia
{fvc_n.dif[0]:+.3f}, IC 95 % {fvc_n.dif[1]:+.3f} a {fvc_n.dif[2]:+.3f}). Pero Lizio predice de
media un {100 * fvc_l.pred:.0f} % cuando en PRO-ACT ocurre un {100 * fvc_l.obs:.0f} %: su fórmula
viene de una cohorte clínica donde la mitad de los pacientes (52 %) recibían gastrostomía, mientras
que en PRO-ACT (pacientes de ensayos clínicos, más leves al entrar) la recibe en 6 meses alrededor
de un {100 * fvc_l.obs:.0f} %. Nuestro modelo predice un {100 * fvc_n.pred:.0f} %. Con SVC en lugar de FVC nuestro modelo
discrimina algo mejor (diferencia {svc_n.dif[0]:+.3f}, IC 95 % {svc_n.dif[1]:+.3f} a
{svc_n.dif[2]:+.3f}). Además, el nuestro estima a la vez la VNI y la muerte, que Lizio no
considera. Para usar Lizio en otra población habría que recalibrar su intercepto.

**3. El modelo funciona de forma parecida en todos los grupos de pacientes.**
{'Ningún subgrupo' if malos.empty else f'{len(malos)} subgrupo(s)'} tiene un error de calibración
de más de 5 puntos a 12 meses. La mayor diferencia está en {peor.variable} {peor.subgrupo}
({peor.causa}: {100 * peor.pred:.1f} % predicho frente a {100 * peor.obs:.1f} % observado). La
gastrostomía se distingue bien en todos los subgrupos (AUC {gas.AUC.min():.2f}–{gas.AUC.max():.2f};
el valor más bajo es en inicio bulbar, donde casi todos tienen riesgo alto y es más difícil
ordenarlos), y la VNI algo peor (AUC {vni.AUC.min():.2f}–{vni.AUC.max():.2f}); el peor caso es
cuando falta el ΔFS (pocos pacientes), que en la práctica es cuando falta la fecha de inicio de
síntomas. En la consulta conviene tener siempre la fecha de inicio y una medida reciente de la
capacidad vital.
"""


# --------------------------------------------------------------------------- #
def main():
    t0 = time.time()
    tiempos = {}
    forma = json.load(open(RES / "modelo_coeficientes.json", encoding="utf-8"))["forma_horizonte"]
    L_main, fold_main = cargar_principal()
    tor_m = pd.read_csv(RES / "odds_ratios.csv")

    tab_a, tor_s, info_a = parte_a(L_main, fold_main, forma, np.random.default_rng(SEMILLA))
    tiempos["A. sensibilidad (CV 5 folds + modelo final + bootstrap)"] = info_a["t"]
    grafico_or_sens(tor_s, tor_m, RES / "robustez_or_sensibilidad.png")

    t = time.time()
    tab_b, calib_b, excl_b = parte_b(L_main, np.random.default_rng(SEMILLA))
    grafico_lizio(calib_b, RES / "robustez_lizio_calibracion.png")
    tiempos["B. Lizio AF-PM (incl. bootstrap)"] = time.time() - t

    t = time.time()
    sg = parte_c(L_main, np.random.default_rng(SEMILLA))
    grafico_subgrupos(sg, RES / "robustez_subgrupos.png")
    tiempos["C. subgrupos (incl. bootstrap)"] = time.time() - t

    txt = informe(tab_a, tor_s, tor_m, info_a, tab_b, excl_b, sg, tiempos)
    (RES / "robustez.md").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nTOTAL {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()

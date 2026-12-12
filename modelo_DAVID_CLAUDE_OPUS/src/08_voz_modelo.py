#!/usr/bin/env python3
"""
08_voz_modelo.py
Modelo de voz -> subescala bulbar del ALSFRS-R (habla + salivación + deglución, 0-12) en los
pacientes con ELA de VOC-ALS (Dubbioso et al., 2024).

Tres conjuntos de variables definidos de antemano (ridge en los tres; máximo 18 variables):
  a) vocal /a/ + velocidad de /pa/ /ta/ /ka/ (calculadas en 07 a partir de los audios);
  b) habla conectada: monólogo, lectura y días de la semana (características precalculadas del
     Excel de VOC-ALS; no hay audio): F0 media y desviación, HNR, log jitter, log shimmer;
  c) todo junto: (a) + de cada tarea conectada F0 desviación, HNR y log shimmer.
Random forest (solo con a) y media de train como comparación.
Imputación, estandarización y alfa (RidgeCV) se ajustan DENTRO de cada fold.
Validación cruzada 5 folds x 10 repeticiones (una fila por persona). Mejor conjunto = menor MAE
(criterio fijado antes de ver los resultados).

Salidas por persona -> SOLO data/processed/ (fuera de git, condiciones de VOC-ALS):
  voz_residuos_cv.parquet (residuos por persona, repetición y conjunto), modelo_voz.json (mejor
  conjunto; NO publicar hasta confirmar la licencia con IDIBELL)
Agregados -> results/: voz_metricas_modelo.json, voz_real_vs_predicho.png
"""
import json
import time
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import RepeatedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_DAVID_CLAUDE_OPUS/
PROC = RAIZ / "data/processed"
RES = RAIZ / "results"
SEMILLA = 42
N_FOLDS, N_REP, N_BOOT = 5, 10, 1000
ALFAS = np.logspace(-2, 3, 30)
UMBRAL_BULBAR = 6
CONECTADA = {"monologue": "monólogo", "reading": "lectura", "weekdays": "días de la semana"}

VARS_A = ["meanF0Hz_A", "stdevF0Hz_A", "HNR_A", "log_jitter_A", "log_shimmer_A",
          "rate_PA", "rate_TA", "rate_KA", "sexo_mujer"]
VARS_B = [f"{k}_{t}" for t in CONECTADA
          for k in ["meanF0Hz", "stdevF0Hz", "HNR", "log_jitter", "log_shimmer"]] + ["sexo_mujer"]
VARS_C = VARS_A + [f"{k}_{t}" for t in CONECTADA for k in ["stdevF0Hz", "HNR", "log_shimmer"]]
CONJUNTOS = {"a": ("vocal /a/ + /pa-ta-ka/", VARS_A),
             "b": ("habla conectada (monólogo, lectura, días)", VARS_B),
             "c": ("todo junto", VARS_C)}
TRAMOS = [("<= 8", -np.inf, 8.5), ("9-11", 8.5, 11.5), ("12", 11.5, np.inf)]


def preparar(df):
    X = pd.DataFrame(index=df.index)
    X["meanF0Hz_A"] = df.meanF0Hz_A_praat
    X["stdevF0Hz_A"] = df.stdevF0Hz_A_praat
    X["HNR_A"] = df.HNR_A_praat
    X["log_jitter_A"] = np.log(df.localJitter_A_praat)
    X["log_shimmer_A"] = np.log(df.localShimmer_A_praat)
    for s in ["PA", "TA", "KA"]:
        X[f"rate_{s}"] = df[f"rate_{s}"]
    for t in CONECTADA:
        X[f"meanF0Hz_{t}"] = df[f"meanF0Hz_{t}"]
        X[f"stdevF0Hz_{t}"] = df[f"stdevF0Hz_{t}"]
        X[f"HNR_{t}"] = df[f"HNR_{t}"]
        X[f"log_jitter_{t}"] = np.log(df[f"localJitter_{t}"])
        X[f"log_shimmer_{t}"] = np.log(df[f"localShimmer_{t}"])
    X["sexo_mujer"] = (df.Sex == "F").astype(float)
    return X


def tramo(b):
    for nombre, lo, hi in TRAMOS:
        if lo < b <= hi:
            return nombre


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan, np.nan
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return p, max(0, c - h), min(1, c + h)


def ridge():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), RidgeCV(alphas=ALFAS))


def modelos():
    """nombre -> (variables, estimador)."""
    m = {f"ridge_{c}": (v, ridge()) for c, (_, v) in CONJUNTOS.items()}
    m["random_forest_a"] = (VARS_A, make_pipeline(
        SimpleImputer(strategy="median"),
        RandomForestRegressor(n_estimators=500, min_samples_leaf=5, random_state=SEMILLA, n_jobs=-1)))
    m["media_train"] = (VARS_A, DummyRegressor(strategy="mean"))
    return m


def metricas(y, p, rng, con_spearman=True):
    mae = np.abs(p - y).mean()
    bs_mae, bs_rho = [], []
    for _ in range(N_BOOT):
        i = rng.integers(0, len(y), len(y))
        bs_mae.append(np.abs(p[i] - y[i]).mean())
        if con_spearman:
            bs_rho.append(spearmanr(y[i], p[i]).statistic)
    real, pred = y <= UMBRAL_BULBAR, p <= UMBRAL_BULBAR
    tr = np.array([tramo(b) for b in y])
    return {"MAE": mae, "MAE_IC": list(np.nanpercentile(bs_mae, [2.5, 97.5])),
            # Spearman de la media de train: constante por fold -> artefacto, no aplica
            "spearman": spearmanr(y, p).statistic if con_spearman else None,
            "spearman_IC": list(np.nanpercentile(bs_rho, [2.5, 97.5])) if con_spearman else None,
            "bulbar_le6": {"n_reales": int(real.sum()), "n_predichos": int(pred.sum()),
                           "sensibilidad": wilson(int((real & pred).sum()), int(real.sum())),
                           "especificidad": wilson(int((~real & ~pred).sum()), int((~real).sum()))},
            "por_tramo": {t: {"n": int((tr == t).sum()), "MAE": float(np.abs(p - y)[tr == t].mean()),
                              "sesgo_medio": float((p - y)[tr == t].mean())} for t, _, _ in TRAMOS}}


def main():
    t0 = time.time()
    warnings.simplefilter("ignore")
    df = pd.read_parquet(PROC / "voz_features.parquet")
    df = df[(df.Category == "ALS") & df.bulbar.notna()].reset_index(drop=True)
    X, y = preparar(df), df.bulbar.to_numpy(float)
    n_conectada = int(X[[v for v in VARS_B if v != "sexo_mujer"]].notna().all(axis=1).sum())
    print(f"Pacientes con ELA y bulbar conocida: {len(df)}; bulbar <= {UMBRAL_BULBAR}: "
          f"{int((y <= UMBRAL_BULBAR).sum())}; con habla conectada completa: {n_conectada}")
    for c, (nombre, v) in CONJUNTOS.items():
        print(f"  conjunto {c} ({nombre}): {len(v)} variables")

    cv = RepeatedKFold(n_splits=N_FOLDS, n_repeats=N_REP, random_state=SEMILLA)
    mods = modelos()
    oof = {m: np.zeros((N_REP, len(y))) for m in mods}
    alfas = {m: [] for m in mods if m.startswith("ridge")}
    for k, (tr, te) in enumerate(cv.split(X)):
        r = k // N_FOLDS
        for nombre, (vars_, est) in modelos().items():
            est.fit(X.iloc[tr][vars_], y[tr])
            oof[nombre][r, te] = est.predict(X.iloc[te][vars_])
            if nombre in alfas:
                alfas[nombre].append(est[-1].alpha_)
    oof = {m: np.clip(v, 0, 12) for m, v in oof.items()}
    pred = {m: v.mean(axis=0) for m, v in oof.items()}

    rng = np.random.default_rng(SEMILLA)
    res = {m: metricas(y, p, rng, con_spearman=(m != "media_train")) for m, p in pred.items()}
    mejor = min(CONJUNTOS, key=lambda c: res[f"ridge_{c}"]["MAE"])
    for m, r in res.items():
        s = r["bulbar_le6"]
        rho = ("no aplica" if r["spearman"] is None else
               f"{r['spearman']:.2f} [{r['spearman_IC'][0]:.2f}-{r['spearman_IC'][1]:.2f}]")
        print(f"{m:<16} MAE {r['MAE']:.2f} [{r['MAE_IC'][0]:.2f}-{r['MAE_IC'][1]:.2f}]  Spearman {rho}"
              f"  bulbar<=6: sens {s['sensibilidad'][0]:.2f} [{s['sensibilidad'][1]:.2f}-"
              f"{s['sensibilidad'][2]:.2f}] (predichos <= 6: {s['n_predichos']})")
    print(f"Mejor conjunto (menor MAE): {mejor} ({CONJUNTOS[mejor][0]})")

    # Residuos por persona, repetición y conjunto (sin promediar) -> fuera de git
    tr_y = [tramo(b) for b in y]
    largo = []
    for c in CONJUNTOS:
        o = oof[f"ridge_{c}"]
        largo.append(pd.DataFrame({
            "conjunto": c, "ID": np.tile(df.ID.to_numpy(), N_REP),
            "repeticion": np.repeat(np.arange(N_REP), len(y)), "bulbar_real": np.tile(y, N_REP),
            "bulbar_pred_voz": o.ravel(), "residuo": (o - y).ravel(), "tramo": np.tile(tr_y, N_REP)}))
    largo = pd.concat(largo, ignore_index=True)
    largo.to_parquet(PROC / "voz_residuos_cv.parquet", index=False)

    # Modelo final (mejor conjunto) -> data/processed/modelo_voz.json (NO publicar)
    vars_m = CONJUNTOS[mejor][1]
    imp, esc, rid = ridge().fit(X[vars_m], y)
    json.dump({
        "AVISO": "NO PUBLICAR hasta confirmar con IDIBELL que las condiciones de uso de VOC-ALS "
                 "(solo investigación no comercial; prohibida la redistribución de datos) permiten "
                 "publicar un modelo derivado en una app pública.",
        "cita_obligatoria": "Dubbioso R, Spisto M, Verde L, et al. Voice signals database of ALS "
                            "patients with different dysarthria severity and healthy controls. "
                            "Scientific Data. 2024;11:800.",
        "conjunto": f"{mejor}: {CONJUNTOS[mejor][0]}",
        "modelo": "Ridge: bulbar_pred = intercepto + sum(coef_j * (x_j - media_j) / escala_j), "
                  "recortado a [0, 12]; ausentes -> mediana",
        "variables": vars_m,
        "transformaciones": {"log_jitter_*": "log(localJitter)", "log_shimmer_*": "log(localShimmer)",
                             "rate_*": "sílabas/s por tramos sonoros (src/07_voz_features.py)",
                             "*_monologue/_reading/_weekdays": "características precalculadas de VOC-ALS "
                             "(Praat; no hay audio de estas tareas en el dataset)"},
        "medianas_imputacion": dict(zip(vars_m, imp.statistics_.tolist())),
        "medias_escalado": dict(zip(vars_m, esc.mean_.tolist())),
        "escalas": dict(zip(vars_m, esc.scale_.tolist())),
        "coeficientes_estandarizados": dict(zip(vars_m, rid.coef_.tolist())),
        "intercepto": float(rid.intercept_), "alfa": float(rid.alpha_), "recorte": [0, 12],
        "praat": {"pitch_floor": 75, "pitch_ceiling": 500, "audio": "8 kHz, 16 bits, mono"},
    }, open(PROC / "modelo_voz.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    # Coeficientes finales de cada conjunto (agregados) y métricas -> results/
    coefs = {}
    for c, (_, v) in CONJUNTOS.items():
        fin = ridge().fit(X[v], y)
        coefs[c] = {"alfa": float(fin[-1].alpha_), "coef": dict(zip(v, fin[-1].coef_.tolist()))}
    rt = {c: {t: {"n_personas": int(sum(x == t for x in tr_y)),
                  "media": float(largo.residuo[(largo.conjunto == c) & (largo.tramo == t)].mean()),
                  "sd": float(largo.residuo[(largo.conjunto == c) & (largo.tramo == t)].std())}
              for t, _, _ in TRAMOS} for c in CONJUNTOS}
    json.dump({"n_pacientes": len(y), "n_bulbar_le6": int((y <= UMBRAL_BULBAR).sum()),
               "n_habla_conectada_completa": n_conectada,
               "cv": f"{N_FOLDS} folds x {N_REP} repeticiones (por persona)",
               "conjuntos": {c: {"descripcion": d, "n_variables": len(v), "variables": v}
                             for c, (d, v) in CONJUNTOS.items()},
               "mejor_conjunto": mejor, "criterio": "menor MAE en CV (fijado de antemano)",
               "alfa_mediana_cv": {m: float(np.median(a)) for m, a in alfas.items()},
               "metricas": res, "coeficientes_finales": coefs, "residuos_por_tramo": rt},
              open(RES / "voz_metricas_modelo.json", "w", encoding="utf-8"), indent=2,
              ensure_ascii=False, default=float)

    # Gráfico agregado (cajas por tramo, sin puntos individuales), un panel por conjunto
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
    grupos = [t for t, _, _ in TRAMOS]
    for ax, c in zip(axes, CONJUNTOS):
        p = pred[f"ridge_{c}"]
        ax.boxplot([p[np.array(tr_y) == t] for t in grupos], showfliers=False, widths=0.5)
        ax.set_xticks(range(1, 4), [f"{t}\n(n = {tr_y.count(t)})" for t in grupos])
        for i, (_, lo, hi) in enumerate(TRAMOS, start=1):
            ax.fill_between([i - 0.3, i + 0.3], max(lo, 0), min(hi, 12), color="#c6f6d5",
                            alpha=0.6, zorder=0)
        ax.axhline(UMBRAL_BULBAR, color="#c53030", ls="--", lw=1)
        ax.set_ylim(0, 12.5)
        ax.set_title(f"({c}) {CONJUNTOS[c][0]}\nMAE {res[f'ridge_{c}']['MAE']:.2f}"
                     + ("  ← mejor" if c == mejor else ""), fontsize=10)
        ax.set_xlabel("Bulbar real (ALSFRS-R, tramo)")
    axes[0].set_ylabel("Bulbar predicha por la voz (ridge, CV)")
    fig.suptitle("Voz → bulbar · predicción fuera de fold (verde: rango real del tramo; rojo: bulbar = 6)")
    fig.tight_layout()
    fig.savefig(RES / "voz_real_vs_predicho.png", dpi=120)
    plt.close(fig)
    print(f"\nGuardado: data/processed/voz_residuos_cv.parquet, data/processed/modelo_voz.json "
          f"(NO publicar), results/voz_metricas_modelo.json, results/voz_real_vs_predicho.png "
          f"({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
11_comparacion_ensemble.py
Fase 4 del modelo final: comparación en la MISMA población y retador "ensemble".

Población: primera visita de la muestra principal (5.152 pacientes), etiquetas y código de
evaluación de 03. Modelos (todas son predicciones fuera de fold):
  - David original  (modelo_DAVID_CLAUDE_OPUS/data/processed/predicciones_cv.parquet)
  - zhip            (modelo_zhip/.../artifacts/oof_state0.parquet, CIF sin calibrar; solo lectura)
  - final           (modelo_FINAL/data/processed/predicciones_cv.parquet)
  - ensemble        media de las incidencias acumuladas de final y zhip, por categoría
El ensemble es SOLO una comparación; no se usa en la app (zhip no es interpretable ni publicable).
AUC con IC 95 % y diferencia frente a David original por bootstrap pareado de pacientes.

Salidas: results/comparacion_final.csv, results/comparacion_final.md (agregados)
"""
import importlib.util
import os
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_FINAL/
REPO = RAIZ.parent
PROC, RES = RAIZ / "data/processed", RAIZ / "results"
DAVID = REPO / "modelo_DAVID_CLAUDE_OPUS/data/processed/predicciones_cv.parquet"
# Las predicciones de zhip se quitaron del repo (commit 517a98d). Se pueden regenerar fuera del
# repo con su código (ALS_ARTIFACT_DIR=/tmp/...) e indicar la ruta con ZHIP_OOF.
ZHIP = Path(os.environ.get("ZHIP_OOF", REPO / "modelo_zhip/gastrostomia-als/artifacts/oof_state0.parquet"))
N_BOOT = 500
CAUSAS = {"solo_gastrostomia": [1], "solo_vni": [2], "ambos": [3], "muerte": [4],
          "respiracion_antes_o_a_la_vez": [2, 3]}
CATS = ["solo_gastrostomia", "solo_vni", "ambos", "muerte"]
ZCAT = {"solo_gastrostomia": "peg", "solo_vni": "niv", "ambos": "both", "muerte": "death"}

spec = importlib.util.spec_from_file_location("lm", RAIZ / "src/03_modelo_landmark.py")
lm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lm)


def matriz(df, pref_fn):
    """Array (n, 12, 5) con las CIF a 6 y 12 meses en las posiciones 5 y 11 (resto 0)."""
    out = np.zeros((len(df), 12, 5))
    for H in (6, 12):
        for j, c in enumerate(CATS, start=1):
            out[:, H - 1, j] = df[pref_fn(c, H)].to_numpy(float)
    return out


def main():
    warnings.simplefilter("ignore")
    L = pd.read_parquet(PROC / "landmarks.parquet").drop_duplicates("landmark_id")
    L = L[L.primera_visita == 1].drop(columns=["s", "y"]).reset_index(drop=True)
    fin = pd.read_parquet(PROC / "predicciones_cv.parquet").set_index("landmark_id")
    dav = pd.read_parquet(DAVID).set_index("landmark_id")
    hay_zhip = ZHIP.exists()
    if hay_zhip:
        zo = pd.read_parquet(ZHIP)
        L = L.merge(zo[["subject_id", "t"] + [f"cif_{z}_{H}m" for z in ZCAT.values() for H in (6, 12)]],
                    left_on=["subject_id", "t0"], right_on=["subject_id", "t"], how="inner")
    else:
        print(f"AVISO: no se encuentra {ZHIP}; se comparan solo David original y final "
              "(zhip y ensemble no disponibles).")
    print(f"Pacientes comunes (primera visita): {len(L):,}")
    C = {"David original": matriz(dav.loc[L.landmark_id], lambda c, H: f"cif_{c}_{H}m"),
         "Final": matriz(fin.loc[L.landmark_id], lambda c, H: f"cif_{c}_{H}m")}
    if hay_zhip:
        C["zhip"] = matriz(L, lambda c, H: f"cif_{ZCAT[c]}_{H}m")
        C["Ensemble (final + zhip)"] = (C["Final"] + C["zhip"]) / 2

    T, E = L.s_evento.to_numpy(), L.cod.to_numpy()
    pac, idx = np.unique(L.subject_id, return_inverse=True)
    rng = np.random.default_rng(42)
    W = [np.bincount(rng.integers(0, len(pac), len(pac)), minlength=len(pac)) for _ in range(N_BOOT)]
    filas = []
    for H in (6, 12):
        for causa, cods in CAUSAS.items():
            caso, ctrl = lm.casos_controles(L, H, cods)
            ms = caso | ctrl
            obs = lm.mens.aj_cif(T, E, cods, H)
            sc = {k: v[:, H - 1][:, cods].sum(axis=1) for k, v in C.items()}
            boot = {k: np.array([roc_auc_score(caso[ms][w[idx][ms] > 0], sc[k][ms][w[idx][ms] > 0],
                                               sample_weight=w[idx][ms][w[idx][ms] > 0]) for w in W])
                    for k in C}
            for k in C:
                p = sc[k]
                dec = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False).to_numpy()
                pts = np.array([(p[dec == d].mean(), lm.mens.aj_cif(T[dec == d], E[dec == d], cods, H))
                                for d in range(10)])
                dif = boot[k] - boot["David original"]
                filas.append({"H": H, "causa": causa, "modelo": k, "casos": int(caso.sum()),
                              "AUC": roc_auc_score(caso[ms], p[ms]),
                              "AUC_lo": np.percentile(boot[k], 2.5), "AUC_hi": np.percentile(boot[k], 97.5),
                              "dif_vs_david": roc_auc_score(caso[ms], p[ms]) - roc_auc_score(caso[ms], sc["David original"][ms]),
                              "dif_lo": np.percentile(dif, 2.5), "dif_hi": np.percentile(dif, 97.5),
                              "pred": p.mean(), "obs": obs, "ici": np.abs(pts[:, 0] - pts[:, 1]).mean()})
    R = pd.DataFrame(filas)
    R.to_csv(RES / "comparacion_final.csv", index=False, float_format="%.4f")
    lin = ["# Comparación final en la misma población", "",
           f"Generado por `src/11_comparacion_ensemble.py`. Primera visita de la muestra principal "
           f"({len(L):,} pacientes comunes a los tres modelos), etiquetas y evaluación de 03. Todas son "
           "predicciones fuera de fold (los folds de zhip son distintos). AUC [IC 95 %]; Δ frente a "
           "David original con IC pareado; predicho / observado (Aalen-Johansen); error de calibración "
           "por deciles. zhip = CIF sin calibrar del estado 0. El ensemble es solo una comparación.", "",
           "| H | Desenlace | Casos | Modelo | AUC [IC 95 %] | Δ vs David [IC] | Pred. / obs. | Error calib. |",
           "|---|---|---|---|---|---|---|---|"]
    for r in R.itertuples():
        d = "—" if r.modelo == "David original" else f"{r.dif_vs_david:+.3f} [{r.dif_lo:+.3f}; {r.dif_hi:+.3f}]"
        lin.append(f"| {r.H} m | {r.causa.replace('_', ' ')} | {r.casos} | {r.modelo} | {r.AUC:.3f} "
                   f"[{r.AUC_lo:.3f}–{r.AUC_hi:.3f}] | {d} | {100 * r.pred:.1f} / {100 * r.obs:.1f} % | "
                   f"{100 * r.ici:.1f} pp |")
    if not hay_zhip:
        lin += ["", "**zhip y ensemble no disponibles en esta ejecución:** las predicciones fuera de "
                "fold de zhip se quitaron del repo. Las cifras de zhip en la misma población están en "
                "`results/modelo_final.md` (evaluación previa con los mismos archivos y el mismo código)."]
    (RES / "comparacion_final.md").write_text("\n".join(lin) + "\n", encoding="utf-8")
    pd.set_option("display.width", 220)
    print(R[["H", "causa", "modelo", "AUC", "dif_vs_david", "dif_lo", "dif_hi", "pred", "obs", "ici"]]
          .round(3).to_string(index=False))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
03b_ablacion.py
Fase 1 del modelo final: ¿qué variables de zhip mejoran la predicción de la VNI?

Bloques fijados ANTES de ver resultados (cada uno se prueba por separado sobre la base de David):
  r1r2        R1 (disnea) y R2 (ortopnea) por separado, en lugar de la subescala respiratoria
  pend_resp   pendiente respiratoria de los últimos 3 meses (>= 2 medidas, >= 30 días)
  total       ALSFRS-R total
  grip        fuerza de prensión (último valor <= 90 días; indicador de ausente)
  interaccion inicio bulbar × bulbar

Mismos 5 folds por paciente que 03 (semilla 42), predicciones fuera de fold, evaluación de 03.
Criterio de aceptación (fijado de antemano) de un bloque, frente a la base:
  1. AUC de solo VNI o de "respiración antes o a la vez" a 6 o 12 meses mejora >= 0,01 y el IC
     95 % de la diferencia (bootstrap pareado por paciente) excluye el 0;
  2. el AUC de solo gastrostomía no baja más de 0,005 (6 y 12 meses);
  3. el error de calibración por deciles no sube más de 0,5 puntos en solo gastrostomía, solo VNI
     ni respiración antes o a la vez (6 y 12 meses);
  4. ningún subgrupo (inicio, terciles de ΔFS, sexo, edad, vc_tipo) con |predicho − observado| > 5
     puntos a 12 meses.
Conjunto de evaluación: primera visita (principal). Excepción: "pend_resp" no existe en la primera
visita (necesita >= 2 visitas), así que ese bloque se evalúa en todas las visitas.
Después se evalúa el modelo con todos los bloques aceptados juntos.

Salidas: results/ablacion.csv, results/ablacion.md, data/processed/oof_ablacion.npz (fuera de git)
"""
import importlib.util
import json
import os
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_FINAL/
PROC, RES = RAIZ / "data/processed", RAIZ / "results"
N_BOOT = {"primera": 500, "todas": 300}
BLOQUES = ["r1r2", "pend_resp", "total", "grip", "interaccion"]
CAUSAS = {"solo_gastrostomia": [1], "solo_vni": [2], "respiracion_antes_o_a_la_vez": [2, 3]}
UMBRAL_AUC, TOL_GASTRO, TOL_ICI, UMBRAL_SUB = 0.01, 0.005, 0.005, 5.0


def cargar_modelo(bloques):
    os.environ["MODELO_BLOQUES"] = ",".join(bloques)
    spec = importlib.util.spec_from_file_location(f"lm_{'_'.join(bloques) or 'base'}",
                                                  RAIZ / "src/03_modelo_landmark.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def oof_config(bloques, L, filas, forma):
    m = cargar_modelo(bloques)
    oof = np.zeros((len(L), m.HMAX, 5))
    metodos = set()
    for f in range(m.N_FOLDS):
        te = (L.fold == f).to_numpy()
        par = m.aprender(L[~te], forma)
        res, _ = m.ajustar(filas[filas.fold != f], par)
        metodos.add(getattr(res, "metodo", "?"))
        oof[te] = m.predecir_cif(res, par, L[te])
    return oof, m, metodos


def subgrupos_max(Lp, cif, m):
    """Máximo |predicho − observado| (puntos) a 12 meses en los subgrupos de 05_robustez."""
    t1, t2 = Lp.dfs.quantile([1 / 3, 2 / 3])
    sub = [Lp.inicio_bulbar == "bulbar", Lp.inicio_bulbar == "no_bulbar",
           Lp.inicio_bulbar == "desconocido", Lp.dfs < t1, (Lp.dfs >= t1) & (Lp.dfs < t2),
           Lp.dfs >= t2, Lp.dfs.isna(), Lp.sexo_mujer == 1, Lp.sexo_mujer == 0, Lp.edad < 60,
           Lp.edad >= 60, Lp.edad.isna(), Lp.vc_tipo == "FVC", Lp.vc_tipo == "SVC", Lp.vc.isna()]
    peor = 0.0
    for mask in sub:
        mk = mask.to_numpy()
        T, E = Lp.s_evento.to_numpy()[mk], Lp.cod.to_numpy()[mk]
        for cods in CAUSAS.values():
            pred = cif[mk, 11][:, cods].sum(axis=1).mean()
            peor = max(peor, 100 * abs(pred - m.mens.aj_cif(T, E, cods, 12)))
    return peor


def main():
    t0 = time.time()
    warnings.simplefilter("ignore")
    forma = json.load(open(RES / "modelo_coeficientes.json", encoding="utf-8"))["forma_horizonte"]
    filas = pd.read_parquet(PROC / "landmarks.parquet")
    L = (filas.drop_duplicates("landmark_id").sort_values("landmark_id")
               .reset_index(drop=True).drop(columns=["s", "y"]))
    base_mod = cargar_modelo([])
    ids = np.sort(L.subject_id.unique())
    perm = np.random.default_rng(base_mod.SEMILLA).permutation(ids)
    fold_de = pd.Series(np.arange(len(perm)) % base_mod.N_FOLDS, index=perm)
    L["fold"] = L.subject_id.map(fold_de).to_numpy()
    filas["fold"] = filas.subject_id.map(fold_de).to_numpy()
    conj = {"primera": (L.primera_visita == 1).to_numpy(), "todas": np.ones(len(L), bool)}

    configs = {"base": []} | {b: [b] for b in BLOQUES}
    oof, metodos = {}, {}
    for nombre, bl in configs.items():
        t = time.time()
        oof[nombre], m, metodos[nombre] = oof_config(bl, L, filas, forma)
        print(f"  {nombre:<12} CV lista ({time.time() - t:.0f} s; {', '.join(metodos[nombre])})")

    filas_r = evaluar_configs(configs, oof, L, conj, m)
    R = pd.DataFrame(filas_r)
    aceptados = decidir(R)
    print("Bloques aceptados:", aceptados or "ninguno")

    # Modelo con todos los bloques aceptados
    if len(aceptados) > 1:
        oof["final"], m, metodos["final"] = oof_config(aceptados, L, filas, forma)
        R = pd.concat([R, pd.DataFrame(evaluar_configs({"final": aceptados}, oof, L, conj, m))])
    R.to_csv(RES / "ablacion.csv", index=False, float_format="%.4f")
    np.savez_compressed(PROC / "oof_ablacion.npz", landmark_id=L.landmark_id.to_numpy(),
                        **{k: v[:, [5, 11]] for k, v in oof.items()})
    escribir(R, aceptados, metodos)
    print(f"Guardado: results/ablacion.csv, results/ablacion.md ({time.time() - t0:.0f} s)")


def evaluar_configs(configs, oof, L, conj, m):
    out = []
    rng = np.random.default_rng(42)
    for cj, mk in conj.items():
        Ls = L[mk].reset_index(drop=True)
        pac, idx = np.unique(Ls.subject_id.to_numpy(), return_inverse=True)
        W = [np.bincount(rng.integers(0, len(pac), len(pac)), minlength=len(pac))
             for _ in range(N_BOOT[cj])]
        for nombre in configs:
            met, _ = m.evaluar(Ls, oof[nombre][mk])
            sub = subgrupos_max(Ls, oof[nombre][mk], m) if cj == "primera" else np.nan
            for H in (6, 12):
                for causa, cods in CAUSAS.items():
                    caso, ctrl = m.casos_controles(Ls, H, cods)
                    ms = caso | ctrl
                    y = caso[ms]
                    s_c = oof[nombre][mk][ms, H - 1][:, cods].sum(axis=1)
                    s_b = oof["base"][mk][ms, H - 1][:, cods].sum(axis=1)
                    ix = idx[ms]
                    dif = []
                    for w in W:
                        ww = w[ix]; ok = ww > 0
                        dif.append(roc_auc_score(y[ok], s_c[ok], sample_weight=ww[ok]) -
                                   roc_auc_score(y[ok], s_b[ok], sample_weight=ww[ok]))
                    r = met[(met.H == H) & (met.causa == causa)].iloc[0]
                    rb = None
                    out.append({"config": nombre, "conjunto": cj, "H": H, "causa": causa,
                                "AUC": r.AUC, "dif_AUC": r.AUC - roc_auc_score(y, s_b),
                                "dif_lo": np.percentile(dif, 2.5), "dif_hi": np.percentile(dif, 97.5),
                                "pred": r.pred, "obs": r.obs, "ici": r.ici, "max_subgrupo_pp": sub})
    R = pd.DataFrame(out)
    # error de calibración de la base para comparar
    return R.to_dict("records")


def decidir(R):
    aceptados = []
    base = R[R.config == "base"].set_index(["conjunto", "H", "causa"])
    for b in BLOQUES:
        cj = "todas" if b == "pend_resp" else "primera"
        r = R[(R.config == b) & (R.conjunto == cj)].set_index(["H", "causa"])
        vni = r.loc[[(H, c) for H in (6, 12) for c in ("solo_vni", "respiracion_antes_o_a_la_vez")]]
        c1 = ((vni.dif_AUC >= UMBRAL_AUC) & (vni.dif_lo > 0)).any()
        c2 = (r.loc[[(6, "solo_gastrostomia"), (12, "solo_gastrostomia")]].dif_AUC >= -TOL_GASTRO).all()
        c3 = all(r.loc[(H, c)].ici - base.loc[(cj, H, c)].ici <= TOL_ICI
                 for H in (6, 12) for c in CAUSAS)
        sub = R[(R.config == b) & (R.conjunto == "primera")].max_subgrupo_pp.max()
        c4 = sub <= UMBRAL_SUB
        R.loc[R.config == b, "criterios"] = f"VNI {'✓' if c1 else '✗'} · gastro {'✓' if c2 else '✗'} · " \
                                           f"calib {'✓' if c3 else '✗'} · subgrupos {'✓' if c4 else '✗'}"
        print(f"  {b:<12} VNI {c1} | gastro {c2} | calibración {c3} | subgrupos {c4} ({sub:.1f} pp)")
        if c1 and c2 and c3 and c4:
            aceptados.append(b)
    return aceptados


def escribir(R, aceptados, metodos):
    lin = ["# Ablación: variables de zhip para la VNI (fase 1 del modelo final)", "",
           "Generado por `src/03b_ablacion.py`. Cada bloque se añade por separado a la base (modelo "
           "landmark de David) con los mismos 5 folds por paciente. Diferencia de AUC frente a la "
           "base con IC 95 % por bootstrap pareado de pacientes.", "",
           "**Criterio fijado de antemano:** el AUC de solo VNI o de respiración antes o a la vez "
           "(6 o 12 m) mejora >= 0,01 con IC > 0; el AUC de gastrostomía no baja más de 0,005; el "
           "error de calibración no sube más de 0,5 puntos; ningún subgrupo con |predicho − "
           "observado| > 5 puntos a 12 m. Se evalúa en la primera visita, salvo `pend_resp` "
           "(en todas las visitas, porque no existe en la primera).", "",
           "**Advertencia:** comparar varios bloques con la misma validación cruzada y quedarse con "
           "los que pasan es algo optimista (selección con los mismos datos que se evalúan).", ""]
    for cj in ["primera", "todas"]:
        lin += [f"## Landmark = {'primera visita' if cj == 'primera' else 'todas las visitas'}", "",
                "| Configuración | H | Causa | AUC | Δ AUC vs base [IC 95 %] | Pred./obs. | Error calib. | Máx. subgrupo |",
                "|---|---|---|---|---|---|---|---|"]
        for r in R[R.conjunto == cj].itertuples():
            d = "—" if r.config == "base" else f"{r.dif_AUC:+.3f} [{r.dif_lo:+.3f}; {r.dif_hi:+.3f}]"
            sub = "" if np.isnan(r.max_subgrupo_pp) else f"{r.max_subgrupo_pp:.1f} pp"
            lin.append(f"| {r.config} | {r.H} m | {r.causa.replace('_', ' ')} | {r.AUC:.3f} | {d} | "
                       f"{100 * r.pred:.1f} / {100 * r.obs:.1f} % | {100 * r.ici:.1f} pp | {sub} |")
        lin.append("")
    crit = R.dropna(subset=["criterios"]).drop_duplicates("config")[["config", "criterios"]] \
        if "criterios" in R else pd.DataFrame()
    lin += ["## Decisión por bloque", "", "| Bloque | Criterios | Aceptado |", "|---|---|---|"]
    for r in crit.itertuples():
        lin.append(f"| {r.config} | {r.criterios} | {'sí' if r.config in aceptados else 'no'} |")
    lin += ["", f"**Bloques aceptados:** {', '.join(aceptados) if aceptados else 'ninguno'}.",
            "", "Método de ajuste por configuración: " + "; ".join(
                f"{k}: {', '.join(sorted(v))}" for k, v in metodos.items()), ""]
    (RES / "ablacion.md").write_text("\n".join(lin), encoding="utf-8")


if __name__ == "__main__":
    main()

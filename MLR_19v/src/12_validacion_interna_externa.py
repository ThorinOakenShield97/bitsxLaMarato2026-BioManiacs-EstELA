#!/usr/bin/env python3
"""
12_validacion_interna_externa.py
Validación "interna-externa" en PRO-ACT: grupos que aproximan orígenes distintos (PRO-ACT no
tiene identificador de ensayo), dejando un grupo fuera cada vez.

Regla de grupos FIJADA ANTES DE VER RESULTADOS (acordada con el equipo):
  Principal: formulario de capacidad vital del paciente (solo FVC / solo SVC / ambos / ninguno,
  según tenga algún registro en F_PROACT_FVC y/o F_PROACT_SVC) × calendario (mensual si la
  mediana de días entre visitas ALSFRS es <= 45; espaciado si > 45). Los grupos con < 300
  pacientes o < 20 eventos a 12 meses de alguna causa evaluada (solo gastrostomía, solo VNI,
  respiración antes o a la vez; primera visita) se agrupan en "otros".
  Secundario: versión del ALSFRS (solo revisado / revisado y también original en alguna visita).

Para cada grupo excluido: se reentrena el modelo final (03: mismo diseño; medianas, indicadores
y coeficientes aprendidos con el resto) y se evalúa en la primera visita del grupo excluido:
AUC (IC 95 % bootstrap de pacientes), predicho / observado (Aalen-Johansen) y error de
calibración por deciles a 6 y 12 meses. Heterogeneidad del AUC: rango y metaanálisis de efectos
aleatorios (DerSimonian-Laird sobre logit(AUC), EE del bootstrap), I², τ² e intervalo de
predicción del 95 %.

Salidas (agregadas; grupos con n >= 20): results/validacion_interna_externa.md y .json
"""
import importlib.util
import json
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score

_spec_v = importlib.util.spec_from_file_location(
    "validar", Path(__file__).resolve().parent.parent / "external_validation/validar.py")
validar = importlib.util.module_from_spec(_spec_v)
_spec_v.loader.exec_module(validar)
COLS_X = ["bulbar", "respiratoria", "vc", "vc_tipo", "peso_pct_cambio", "dfs", "pend_bulbar",
          "pend_vc", "edad", "sexo_mujer", "inicio_bulbar", "meses_desde_inicio"]

RAIZ = Path(__file__).resolve().parent.parent   # modelo_FINAL/
SRC, PROC, RES = RAIZ / "src", RAIZ / "data/processed", RAIZ / "results"
N_BOOT = 300
N_MIN = 20
MIN_PACIENTES, MIN_EVENTOS = 300, 20
CAUSAS = {"solo_gastrostomia": [1], "solo_vni": [2], "respiracion_antes_o_a_la_vez": [2, 3]}
MENSUAL_MAX_DIAS = 45
warnings.simplefilter("ignore")


def cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, SRC / archivo)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def grupos(L, vis, m01):
    ids = set(L.subject_id)
    con = {}
    for f in ("FVC", "SVC"):
        d = m01.leer(f, ["subject_id"])
        con[f] = set(d.subject_id) & ids
    def vcform(s):
        a, b = s in con["FVC"], s in con["SVC"]
        return "ambos" if a and b else "solo_FVC" if a else "solo_SVC" if b else "sin_CV"
    inter = (vis.sort_values(["subject_id", "dia"]).groupby("subject_id").dia
             .apply(lambda d: d.diff().median()))
    cal = np.where(inter <= MENSUAL_MAX_DIAS, "mensual", "espaciado")
    cal = pd.Series(cal, index=inter.index)
    g = pd.Series({s: f"{vcform(s)}·{cal.get(s, 'espaciado')}" for s in ids})
    # Fusión en "otros" (regla fijada): < 300 pacientes o < 20 eventos a 12 m de alguna causa
    Lp = L[L.primera_visita == 1].set_index("subject_id")
    def ok(nombre):
        s = g[g == nombre].index
        if len(s) < MIN_PACIENTES:
            return False
        sub = Lp.loc[s]
        return all(((sub.cod.isin(c)) & (sub.s_evento <= 12)).sum() >= MIN_EVENTOS for c in CAUSAS.values())
    validos = {n for n in g.unique() if ok(n)}
    principal = g.where(g.isin(validos), "otros")
    orig = vis.groupby("subject_id").ALSFRS_Total.apply(lambda x: x.notna().any())
    secundario = pd.Series(np.where(orig.reindex(list(ids)).fillna(False), "R_y_original", "solo_R"),
                           index=list(ids))
    return principal, secundario, g


def recalibracion_grupo(res, par, cols, forma, Lt, cif):
    """Recalibración del intercepto (validar.py) en el grupo excluido, con el modelo entrenado sin él."""
    modelo_tr = {"variables": cols, "forma_horizonte": forma,
                 "coeficientes": {c: {v: float(res.params.iloc[i, j]) for i, v in enumerate(cols)}
                                  for j, c in enumerate(validar.CATS)},
                 "medianas_imputacion": par["medianas"], "moda_sexo_mujer": par["moda_sexo"]}
    Lv = []
    for i, r in enumerate(Lt[COLS_X + ["s_evento", "cod", "subject_id"]].to_dict("records")):
        x = {k: (None if isinstance(r[k], float) and np.isnan(r[k]) else r[k]) for k in COLS_X}
        Lv.append({"x": x, "s": int(r["s_evento"]), "cod": int(r["cod"]), "pid": r["subject_id"],
                   "cif": cif[i, :, 1:].tolist()})
    rc = validar.bloque_recalibracion(Lv, modelo_tr)
    sel = lambda lista: [f for f in lista if f["causa"] in CAUSAS]
    return {"delta_intercepto": rc["delta_intercepto"], "causas_recalibradas": rc["causas_recalibradas"],
            "antes": sel(rc["antes"]), "despues_en_muestra": sel(rc["despues_en_muestra"]),
            "despues_validacion_cruzada_2_mitades": sel(rc["despues_validacion_cruzada_2_mitades"])}


def evaluar_grupo(lm, L, filas, forma, grupo_de, nombre, rng):
    te_ids = set(grupo_de[grupo_de == nombre].index)
    tr_L, tr_f = L[~L.subject_id.isin(te_ids)], filas[~filas.subject_id.isin(te_ids)]
    par = lm.aprender(tr_L, forma)
    res, _ = lm.ajustar(tr_f, par)
    Lt = L[L.subject_id.isin(te_ids) & (L.primera_visita == 1)].reset_index(drop=True)
    cif = lm.predecir_cif(res, par, Lt)
    recal = recalibracion_grupo(res, par, list(lm.disenar(Lt.head(1), par, np.array([1])).columns), forma, Lt, cif)
    out = []
    T, E = Lt.s_evento.to_numpy(), Lt.cod.to_numpy()
    for H in (6, 12):
        for causa, cods in CAUSAS.items():
            caso, ctrl = lm.casos_controles(Lt, H, cods)
            m = caso | ctrl
            p = cif[:, H - 1][:, cods].sum(axis=1)
            y, s = caso[m], p[m]
            auc = roc_auc_score(y, s)
            boot = []
            for _ in range(N_BOOT):
                i = rng.integers(0, len(y), len(y))
                if y[i].any() and (~y[i]).any():
                    boot.append(roc_auc_score(y[i], s[i]))
            lb = np.log(np.clip(boot, 1e-6, 1 - 1e-6) / (1 - np.clip(boot, 1e-6, 1 - 1e-6)))
            obs = lm.mens.aj_cif(T, E, cods, H)
            dec = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False).to_numpy()
            ici = float(np.mean([abs(p[dec == d].mean() - lm.mens.aj_cif(T[dec == d], E[dec == d], cods, H))
                                 for d in range(10)]))
            out.append({"grupo": nombre, "H": H, "causa": causa, "n": len(Lt), "casos": int(y.sum()),
                        "controles": int((~y).sum()), "AUC": auc,
                        "AUC_IC95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                        "logit_AUC": float(np.log(auc / (1 - auc))), "ee_logit_AUC": float(np.std(lb, ddof=1)),
                        "predicho": float(p.mean()), "observado": float(obs),
                        "error_calibracion_deciles": ici,
                        "pred_menos_obs_pp": float(100 * (p.mean() - obs)), "metodo_ajuste": getattr(res, "metodo", "")})
    return out, recal


def metaanalisis(filas):
    """DerSimonian-Laird sobre logit(AUC). Devuelve AUC combinado, IC, τ², I² e intervalo de predicción."""
    y = np.array([f["logit_AUC"] for f in filas]); se = np.array([f["ee_logit_AUC"] for f in filas])
    w = 1 / se ** 2
    k = len(y)
    mu_f = (w * y).sum() / w.sum()
    Q = (w * (y - mu_f) ** 2).sum()
    c = w.sum() - (w ** 2).sum() / w.sum()
    tau2 = max(0.0, (Q - (k - 1)) / c) if k > 1 else 0.0
    wr = 1 / (se ** 2 + tau2)
    mu = (wr * y).sum() / wr.sum()
    se_mu = np.sqrt(1 / wr.sum())
    i2 = max(0.0, (Q - (k - 1)) / Q) if Q > 0 else 0.0
    t = stats.t.ppf(0.975, k - 2) if k > 2 else np.nan
    pi = (mu - t * np.sqrt(tau2 + se_mu ** 2), mu + t * np.sqrt(tau2 + se_mu ** 2)) if k > 2 else (np.nan, np.nan)
    ex = lambda z: float(1 / (1 + np.exp(-z)))
    return {"k": k, "AUC_combinado": ex(mu), "IC95": [ex(mu - 1.96 * se_mu), ex(mu + 1.96 * se_mu)],
            "intervalo_prediccion_95": [ex(pi[0]), ex(pi[1])] if k > 2 else None,
            "tau2_logit": float(tau2), "I2": float(i2), "Q": float(Q),
            "rango_AUC": [float(min(f["AUC"] for f in filas)), float(max(f["AUC"] for f in filas))]}


def main():
    t0 = time.time()
    lm = cargar("modelo_landmark", "03_modelo_landmark.py")
    m01 = cargar("preparar", "01_preparar_datos.py")
    forma = json.load(open(RES / "modelo_coeficientes.json", encoding="utf-8"))["forma_horizonte"]
    filas = pd.read_parquet(PROC / "landmarks.parquet")
    L = filas.drop_duplicates("landmark_id").drop(columns=["s", "y"]).reset_index(drop=True)
    vis = pd.read_parquet(PROC / "visitas.parquet")
    vis = vis[vis.muestra_principal]
    principal, secundario, crudo = grupos(L, vis, m01)
    rng = np.random.default_rng(42)
    salida = {"regla": {"principal": "formulario de capacidad vital (solo_FVC/solo_SVC/ambos/sin_CV) × calendario "
                                     f"(mensual si mediana entre visitas <= {MENSUAL_MAX_DIAS} días); grupos con "
                                     f"< {MIN_PACIENTES} pacientes o < {MIN_EVENTOS} eventos a 12 m de alguna causa -> 'otros'",
                        "secundario": "versión del ALSFRS: solo_R / R_y_original",
                        "fijada_antes_de_resultados": True},
              "grupos_crudos": {k: int(v) for k, v in crudo.value_counts().items() if v >= N_MIN}}
    for nombre_part, part in [("principal", principal), ("secundario", secundario)]:
        filas_r, recal = [], {}
        for g in sorted(part.unique()):
            n = int((part == g).sum())
            if n < N_MIN:
                continue
            t = time.time()
            fr, recal[g] = evaluar_grupo(lm, L, filas, forma, part, g, rng)
            filas_r += fr
            print(f"  [{nombre_part}] {g:<24} n={n:5d} ({time.time() - t:.0f} s)")
        meta = {}
        for H in (6, 12):
            for causa in CAUSAS:
                fs = [f for f in filas_r if f["H"] == H and f["causa"] == causa]
                meta[f"{causa}_{H}m"] = metaanalisis(fs)
        salida[nombre_part] = {"grupos": {g: int((part == g).sum()) for g in sorted(part.unique())},
                               "resultados": filas_r, "metaanalisis": meta,
                               "recalibracion": recal, "recalibracion_resumen": resumen_recal(recal)}
    json.dump(salida, open(RES / "validacion_interna_externa.json", "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    escribir_md(salida)
    print(f"Guardado: results/validacion_interna_externa.md/.json ({time.time() - t0:.0f} s)")


def resumen_recal(recal):
    """Media entre grupos de |predicho − observado| y del error por grupos de riesgo (pp)."""
    out = []
    for H in (6, 12):
        for causa in CAUSAS:
            fila = {"H": H, "causa": causa}
            for clave, nombre in [("antes", "antes"), ("despues_en_muestra", "en_muestra"),
                                  ("despues_validacion_cruzada_2_mitades", "validacion_cruzada")]:
                v = [next(f for f in r[clave] if f["H"] == H and f["causa"] == causa) for r in recal.values()]
                fila[f"media_abs_pred_menos_obs_pp_{nombre}"] = float(np.mean([abs(x["predicho_menos_observado_pp"]) for x in v]))
                fila[f"max_abs_pred_menos_obs_pp_{nombre}"] = float(np.max([abs(x["predicho_menos_observado_pp"]) for x in v]))
                e = [x["error_calibracion_grupos_pp"] for x in v if x["error_calibracion_grupos_pp"] is not None]
                fila[f"media_error_grupos_pp_{nombre}"] = float(np.mean(e)) if e else None
            out.append(fila)
    return out


def recal_txt(pr):
    rr = {(f["H"], f["causa"]): f for f in pr["recalibracion_resumen"]}
    v, r, g = rr[(12, "solo_vni")], rr[(12, "respiracion_antes_o_a_la_vez")], rr[(12, "solo_gastrostomia")]
    aucs = [abs(a["AUC"] - b["AUC"]) for x in pr["recalibracion"].values()
            for a, b in zip(x["antes"], x["despues_validacion_cruzada_2_mitades"])
            if a["AUC"] is not None and b["AUC"] is not None]
    return (f"- **Recalibrar el intercepto lo corrige casi del todo.** Con un desplazamiento por causa "
            f"estimado en el propio centro (validación cruzada en dos mitades), la diferencia media entre "
            f"predicho y observado a 12 meses baja de {v['media_abs_pred_menos_obs_pp_antes']:.1f} a "
            f"{v['media_abs_pred_menos_obs_pp_validacion_cruzada']:.1f} puntos en VNI (peor grupo "
            f"{v['max_abs_pred_menos_obs_pp_antes']:.1f} → {v['max_abs_pred_menos_obs_pp_validacion_cruzada']:.1f}), de "
            f"{r['media_abs_pred_menos_obs_pp_antes']:.1f} a {r['media_abs_pred_menos_obs_pp_validacion_cruzada']:.1f} "
            f"en respiración antes o a la vez y de {g['media_abs_pred_menos_obs_pp_antes']:.1f} a "
            f"{g['media_abs_pred_menos_obs_pp_validacion_cruzada']:.1f} en gastrostomía. El error por grupos de "
            f"riesgo de VNI baja de {v['media_error_grupos_pp_antes']:.1f} a {v['media_error_grupos_pp_validacion_cruzada']:.1f} "
            f"puntos (el intercepto corrige el nivel, no la pendiente). El AUC apenas cambia (≤ {max(aucs):.2f}). "
            "Necesita unos cientos de pacientes del centro con seguimiento a 12 meses y >= 20 eventos por causa.")


def escribir_md(s):
    nom = {"solo_gastrostomia": "solo gastrostomía", "solo_vni": "solo VNI",
           "respiracion_antes_o_a_la_vez": "respiración antes o a la vez"}
    L = ["# Validación interna-externa en PRO-ACT (dejar un grupo fuera)", "",
         "Generado por `src/12_validacion_interna_externa.py`. PRO-ACT no identifica el ensayo de "
         "origen; los grupos lo aproximan con una regla **fijada antes de ver resultados**:", "",
         f"- **Principal:** {s['regla']['principal']}.",
         f"- **Secundario:** {s['regla']['secundario']}.", "",
         "Para cada grupo se reentrena el modelo final con el resto (medianas, indicadores y "
         "coeficientes aprendidos sin el grupo) y se evalúa en la primera visita del grupo excluido. "
         "AUC con IC 95 % por bootstrap de pacientes; predicho / observado con Aalen-Johansen; error "
         "de calibración por deciles. Metaanálisis de efectos aleatorios (DerSimonian-Laird sobre "
         "logit del AUC) con I² e intervalo de predicción del 95 %.", ""]
    for part in ("principal", "secundario"):
        d = s[part]
        L += [f"## Partición {part}", "",
              "Grupos (pacientes): " + ", ".join(f"{g} {n:,}" for g, n in d["grupos"].items()), "",
              "| Grupo excluido | H | Desenlace | n | Casos | AUC [IC 95 %] | Predicho / observado | Dif. (pp) | Error calib. |",
              "|---|---|---|---|---|---|---|---|---|"]
        for f in d["resultados"]:
            L.append(f"| {f['grupo']} | {f['H']} m | {nom[f['causa']]} | {f['n']:,} | {f['casos']} | "
                     f"{f['AUC']:.3f} [{f['AUC_IC95'][0]:.3f}–{f['AUC_IC95'][1]:.3f}] | "
                     f"{100 * f['predicho']:.1f} / {100 * f['observado']:.1f} % | {f['pred_menos_obs_pp']:+.1f} | "
                     f"{100 * f['error_calibracion_deciles']:.1f} pp |")
        L += ["", "**Heterogeneidad del AUC (efectos aleatorios):**", "",
              "| Desenlace | Grupos | Rango AUC | AUC combinado [IC 95 %] | Intervalo de predicción 95 % | I² |",
              "|---|---|---|---|---|---|"]
        for k, m in d["metaanalisis"].items():
            causa, H = k.rsplit("_", 1)
            pi = m["intervalo_prediccion_95"]
            L.append(f"| {nom[causa]} {H} | {m['k']} | {m['rango_AUC'][0]:.3f}–{m['rango_AUC'][1]:.3f} | "
                     f"{m['AUC_combinado']:.3f} [{m['IC95'][0]:.3f}–{m['IC95'][1]:.3f}] | "
                     f"{'—' if pi is None else f'{pi[0]:.3f}–{pi[1]:.3f}'} | {100 * m['I2']:.0f} % |")
        L.append("")
    for part in ("principal", "secundario"):
        d = s[part]
        L += [f"## Recalibración del intercepto en el grupo excluido (partición {part})", "",
              "Con `external_validation/validar.py`: un desplazamiento δ por causa sumado al intercepto, "
              "que iguala la incidencia predicha y la observada a 12 meses en el grupo. *En muestra* es "
              "optimista (δ se estima y evalúa con los mismos pacientes); *validación cruzada* estima δ "
              "en una mitad de pacientes del grupo y evalúa en la otra.", "",
              "| H | Desenlace | Media |pred − obs| antes | En muestra | Validación cruzada | Máx. antes → VC | Error por grupos de riesgo antes → VC |",
              "|---|---|---|---|---|---|---|"]
        for f in d["recalibracion_resumen"]:
            L.append(f"| {f['H']} m | {nom[f['causa']]} | {f['media_abs_pred_menos_obs_pp_antes']:.1f} pp | "
                     f"{f['media_abs_pred_menos_obs_pp_en_muestra']:.1f} pp | {f['media_abs_pred_menos_obs_pp_validacion_cruzada']:.1f} pp | "
                     f"{f['max_abs_pred_menos_obs_pp_antes']:.1f} → {f['max_abs_pred_menos_obs_pp_validacion_cruzada']:.1f} pp | "
                     f"{f['media_error_grupos_pp_antes']:.1f} → {f['media_error_grupos_pp_validacion_cruzada']:.1f} pp |")
        L += ["", "δ por grupo (sumado a β0): " + "; ".join(
            f"{g}: " + ", ".join(f"{k.replace('solo_', '')} {v:+.2f}" for k, v in r["delta_intercepto"].items())
            for g, r in d["recalibracion"].items()), ""]
    pr = s["principal"]
    def rango(campo, causa, H):
        v = [f[campo] for f in pr["resultados"] if f["causa"] == causa and f["H"] == H]
        return min(v), max(v)
    mg, mv, mr = (pr["metaanalisis"][f"{c}_12m"] for c in CAUSAS)
    dg, dv, dr = (rango("pred_menos_obs_pp", c, 12) for c in CAUSAS)
    L += ["## Conclusión (en lenguaje sencillo)", "",
          f"- **La capacidad de ordenar a los pacientes se mantiene al cambiar de grupo.** A 12 meses, "
          f"el AUC de gastrostomía va de {mg['rango_AUC'][0]:.2f} a {mg['rango_AUC'][1]:.2f} (combinado "
          f"{mg['AUC_combinado']:.2f}, I² {100 * mg['I2']:.0f} %) y el de VNI de {mv['rango_AUC'][0]:.2f} a "
          f"{mv['rango_AUC'][1]:.2f} (combinado {mv['AUC_combinado']:.2f}); algo por debajo de la CV "
          "habitual (0,82 y 0,71), como es esperable al evaluar fuera del grupo de entrenamiento.",
          f"- **La cifra absoluta no se mantiene tan bien.** La diferencia entre riesgo predicho y "
          f"observado a 12 meses va de {dg[0]:+.0f} a {dg[1]:+.0f} puntos en gastrostomía y de "
          f"{dv[0]:+.0f} a {dv[1]:+.0f} en VNI ({dr[0]:+.0f} a {dr[1]:+.0f} en respiración antes o a la vez), "
          "según el grupo: la frecuencia de VNI depende mucho del origen de los pacientes (práctica "
          "clínica, calendario de visitas). En un centro nuevo conviene **recalibrar** (al menos el "
          "intercepto de cada causa) antes de usar las cifras absolutas; el orden de riesgo sí es "
          "transportable.",
          recal_txt(pr),
          "- Cuando el grupo excluido es el de solo SVC (y, en la partición secundaria, el de solo R), MNLogit no converge con el resto y se usa el "
          "respaldo L2 (sin IC de los OR; no afecta a las predicciones).",
          "- Los grupos aproximan orígenes, no son ensayos reales. La validación externa de verdad "
          "queda para ASSESS ALL ALS (`external_validation/`).", ""]
    (RES / "validacion_interna_externa.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()

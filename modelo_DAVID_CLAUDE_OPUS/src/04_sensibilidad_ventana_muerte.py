#!/usr/bin/env python3
"""
04_sensibilidad_ventana_muerte.py
Análisis de sensibilidad de la decisión 7 (la muerte cuenta como evento si ocurre como mucho
1 mes después de la última visita ALSFRS sin evento previo). El modelo principal NO cambia.

Para ventanas de 1, 2 y 3 meses (30, 60 y 90 días; 30.44·m días) se recalculan los primeros
eventos, se reconstruyen los landmarks (misma función que 02_tabla_landmarks.py) y se repite la
validación cruzada del modelo landmark (misma forma del horizonte, misma semilla y mismos folds
por paciente). Se evalúa con landmark = primera visita a 6 y 12 meses.

Salida: results/sensibilidad_ventana_muerte.md, que se incrusta en results/metricas.md
(aquí mismo y también cada vez que se ejecuta 03_modelo_landmark.py).
"""
import importlib.util
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_DAVID_CLAUDE_OPUS/
PROC = RAIZ / "data/processed"
RES = RAIZ / "results"
DIAS_MES = 30.44
VENTANAS = {30: 1 * DIAS_MES, 60: 2 * DIAS_MES, 90: 3 * DIAS_MES}
CAUSAS_TABLA = ["solo_gastrostomia", "solo_vni", "muerte", "respiracion_antes_o_a_la_vez"]
UMBRAL_PP = 2.0   # cambio máximo aceptable (puntos) en gastrostomía y VNI


def cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / "src" / archivo)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def eventos_con_ventana(ev, ventana):
    """Recalcula primer evento: gastrostomía/VNI no cambian; muerte si <= ventana tras la última visita."""
    ev = ev.copy()
    sin_alsfrs = ev.dia_gastro.isna() & ev.dia_vni.isna()
    muerte = sin_alsfrs & ev.dia_muerte.notna() & (ev.dia_muerte <= ev.dia_ultima_visita + ventana)
    cens = sin_alsfrs & ~muerte
    ev.loc[muerte, "primer_evento_cod"] = 4
    ev.loc[muerte, "dia_evento"] = ev.loc[muerte, "dia_muerte"]
    ev.loc[cens, "primer_evento_cod"] = 0
    ev.loc[cens, "dia_evento"] = ev.loc[cens, "dia_ultima_visita"]
    return ev, int(muerte.sum())


def main():
    t0 = time.time()
    tl = cargar("tabla_landmarks", "02_tabla_landmarks.py")
    lm = cargar("modelo_landmark", "03_modelo_landmark.py")
    forma = json.load(open(RES / "modelo_coeficientes.json", encoding="utf-8"))["forma_horizonte"]

    vis = pd.read_parquet(PROC / "visitas.parquet")
    ev = pd.read_parquet(PROC / "eventos.parquet")
    ev, vis = ev[ev.muestra_principal].copy(), vis[vis.muestra_principal].copy()

    # Mismos folds que 03_modelo_landmark.py
    ids = np.sort(ev.subject_id.unique())
    perm = np.random.default_rng(lm.SEMILLA).permutation(ids)
    fold_de = pd.Series(np.arange(len(perm)) % lm.N_FOLDS, index=perm)

    res, n_muertes = {}, {}
    for w, ventana in VENTANAS.items():
        t = time.time()
        ev_w, n_muertes[w] = eventos_con_ventana(ev, ventana)
        L, filas = tl.construir(vis, ev_w)
        L = L.drop(columns=["R_3_Respiratory_Insufficiency", "Q3_Swallowing",
                            "Q5b_Cutting_with_Gastrostomy"])
        L["fold"] = L.subject_id.map(fold_de).to_numpy()
        filas["fold"] = filas.subject_id.map(fold_de).to_numpy()
        oof = np.zeros((len(L), lm.HMAX, 5))
        for f in range(lm.N_FOLDS):
            te = (L.fold == f).to_numpy()
            par = lm.aprender(L[~te], forma)
            r, _ = lm.ajustar(filas[filas.fold != f], par)
            oof[te] = lm.predecir_cif(r, par, L[te])
        prim = (L.primera_visita == 1).to_numpy()
        met, _ = lm.evaluar(L[prim].reset_index(drop=True), oof[prim])
        res[w] = met.set_index(["H", "causa"])
        print(f"Ventana {w} días: {n_muertes[w]} muertes como primer evento, "
              f"{len(L):,} landmarks ({time.time() - t:.0f} s)")

    # Tabla y conclusión
    lin = ["<!-- sensibilidad ventana muerte: generado por src/04_sensibilidad_ventana_muerte.py -->",
           "## Sensibilidad: ventana de la muerte tras la última visita (decisión 7)",
           "Mismo modelo landmark, misma CV (5 folds por paciente, semilla 42), landmark = primera "
           "visita. Cada celda: AUC · predicho / observado (Aalen-Johansen). Ventanas de 1, 2 y 3 "
           "meses (30,44 · m días).", "",
           "| Horizonte | Causa | " + " | ".join(f"{w} días ({n_muertes[w]} muertes)" for w in VENTANAS) + " |",
           "|---|---|" + "---|" * len(VENTANAS)]
    for H in lm.HORIZONTES_EVAL:
        for c in CAUSAS_TABLA:
            celdas = [f"{res[w].loc[(H, c), 'AUC']:.3f} · {100 * res[w].loc[(H, c), 'pred']:.1f} / "
                      f"{100 * res[w].loc[(H, c), 'obs']:.1f} %" for w in VENTANAS]
            lin.append(f"| {H} m | {c.replace('_', ' ')} | " + " | ".join(celdas) + " |")

    cambios = []
    for H in lm.HORIZONTES_EVAL:
        for c in ["solo_gastrostomia", "solo_vni"]:
            for w in (60, 90):
                a, b = res[30].loc[(H, c)], res[w].loc[(H, c)]
                cambios.append(max(100 * abs(a.AUC - b.AUC), 100 * abs(a.pred - b.pred),
                                   100 * abs(a.obs - b.obs)))
    max_cambio = max(cambios)
    estable = max_cambio < UMBRAL_PP
    m30, m90 = res[30].loc[(12, "muerte")], res[90].loc[(12, "muerte")]
    conclusion = (
        f"**Conclusión:** en gastrostomía y VNI el cambio máximo entre 30 y 60/90 días es de "
        f"{max_cambio:.1f} puntos (AUC × 100, riesgo predicho u observado), "
        + ("por debajo de 2 puntos: **se mantiene la ventana de 30 días como principal**. "
           if estable else "por encima de 2 puntos: **conviene revisar la decisión 7 con el equipo**. ")
        + f"Lo que sí cambia es la muerte como primer evento: a 12 meses pasa de "
        f"{100 * m30.obs:.1f} % a {100 * m90.obs:.1f} % observada con 90 días, así que la "
        f"probabilidad de muerte sin evento previo del modelo principal es una estimación baja.")
    lin += ["", conclusion, "<!-- fin sensibilidad -->", ""]
    texto = "\n".join(lin)
    (RES / "sensibilidad_ventana_muerte.md").write_text(texto, encoding="utf-8")

    # Incrustar en metricas.md (antes de la interpretación clínica; reemplaza si ya existe)
    met_path = RES / "metricas.md"
    m = met_path.read_text(encoding="utf-8")
    ini, fin = "<!-- sensibilidad ventana muerte", "<!-- fin sensibilidad -->"
    if ini in m:
        a = m.index(ini)
        b = m.index(fin) + len(fin) + 1
        m = m[:a] + texto + m[b:]
    elif "## Interpretación clínica" in m:
        a = m.index("## Interpretación clínica")
        m = m[:a] + texto + "\n" + m[a:]
    else:
        m += "\n" + texto
    met_path.write_text(m, encoding="utf-8")

    print("\n" + texto)
    print(f"\nTotal: {time.time() - t0:.0f} s. Guardado en results/sensibilidad_ventana_muerte.md "
          f"e incrustado en results/metricas.md")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
02_tabla_landmarks.py
Tabla de landmarks (super-landmarking en tiempo discreto) para el modelo principal.

- Cada visita de muestra_principal anterior al primer evento es un landmark t0.
- Filas s = 1..12: intervalo (t0 + 30.44·(s-1), t0 + 30.44·s], hasta el primer evento o la
  censura (última visita). Covariables fijas = las de la visita t0 (pendientes hasta t0).
- y: 0 sin evento, 1 solo gastrostomía, 2 solo VNI, 3 ambos, 4 muerte, en el intervalo s en
  que cae la visita del evento (o Death_Days).

Además escribe docs/comprobaciones_etiquetas.md (R_3 en riesgo, Q3/Q5b, rebotes, muerte) y
results/histograma_dias_ultima_visita_muerte.png.

Entrada: data/processed/visitas.parquet, eventos.parquet
Salida:  data/processed/landmarks.parquet (una fila por landmark y mes s)
"""
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_FINAL/
PROC = RAIZ / "data/processed"
RES = RAIZ / "results"
DOCS = RAIZ / "docs"
DIAS_MES = 30.44
HMAX = 12

COVARIABLES = ["bulbar", "respiratoria", "vc", "vc_tipo", "peso_pct_cambio", "dfs",
               "pend_bulbar", "pend_vc", "edad", "sexo_mujer", "inicio_bulbar",
               "meses_desde_inicio", "ALSFRS_R_Total", "R_3_Respiratory_Insufficiency",
               "Q3_Swallowing", "Q5b_Cutting_with_Gastrostomy", "es_alsfrs_r",
               # modelo final (bloques de la ablación)
               "R_1_Dyspnea", "R_2_Orthopnea", "pend_resp_3m", "grip_kg"]


def construir(vis, ev):
    info = ev.set_index("subject_id")
    L = vis[["subject_id", "dia"] + COVARIABLES].rename(columns={"dia": "t0"}).copy()
    L["cod"] = L.subject_id.map(info.primer_evento_cod)
    L["dia_evento"] = L.subject_id.map(info.dia_evento)   # censura: última visita
    # Landmark válido: antes del primer evento (o de la censura). Para eventos ALSFRS la propia
    # visita del evento no es landmark; para muerte/censura toda visita <= última visita.
    L = L[L.t0 < L.dia_evento].copy()
    L["s_evento"] = np.ceil((L.dia_evento - L.t0) / DIAS_MES).astype(int)
    L["primera_visita"] = (L.t0 == L.subject_id.map(info.dia_primera_visita)).astype(int)
    L = L.sort_values(["subject_id", "t0"]).reset_index(drop=True)
    L["landmark_id"] = np.arange(len(L))

    n = np.minimum(L.s_evento, HMAX).to_numpy()
    filas = L.loc[L.index.repeat(n)].reset_index(drop=True)
    filas["s"] = np.concatenate([np.arange(1, k + 1) for k in n])
    evento_aqui = (filas.s == filas.s_evento) & (filas.cod > 0)
    filas["y"] = np.where(evento_aqui, filas.cod, 0).astype(int)
    return L, filas


def comprobaciones(vis, ev, L):
    lin = ["# Comprobaciones de las etiquetas", "",
           "Generado por `src/02_tabla_landmarks.py` (muestra principal).", ""]
    # 1. R_3 en las filas en riesgo (landmarks)
    r3 = L.R_3_Respiratory_Insufficiency
    assert ((r3 > 3) | r3.isna()).all(), "R_3 <= 3 en un landmark en riesgo: fuga"
    sin_r = int(r3.isna().sum())
    lin += ["## 1. R_3 en los landmarks en riesgo",
            f"- assert `R_3 > 3 o NaN` en todos los landmarks: **superado** ({len(L):,} landmarks).",
            f"- R_3 == 4: {int((r3 == 4).sum()):,}; R_3 == 3,5 (media de registros del mismo día): "
            f"{int((r3 == 3.5).sum()):,}; R_3 ausente (visita con ALSFRS original, sin ítems "
            f"respiratorios): **{sin_r:,}** ({100 * sin_r / len(L):.1f} %). Estos se mantienen con la "
            f"subescala respiratoria imputada (mediana de train) + indicador.",
            "- Por tanto, la subescala respiratoria previa al evento solo varía por R1 + R2 "
            "(y R_3 = 4), sin fuga directa del ítem que define la VNI.", ""]
    q3 = L.Q3_Swallowing
    assert ((q3 > 1) | q3.isna()).all() and L.Q5b_Cutting_with_Gastrostomy.isna().all(), \
        "criterio de gastrostomía en un landmark en riesgo: fuga"
    lin += [f"- Igualmente, en todos los landmarks Q3 > 1 (o ausente) y Q5b vacío (assert superado). "
            f"Q3 = 2 en {int((q3 == 2).sum()):,} landmarks ({100 * (q3 == 2).mean():.1f} %).", ""]

    # 2. Q3 <= 1 vs Q5b en la visita del evento de gastrostomía
    info = ev.set_index("subject_id")
    g = vis.merge(info[["dia_gastro"]], left_on="subject_id", right_index=True)
    eg = g[g.dia == g.dia_gastro]
    q3b, q5b = eg.Q3_Swallowing <= 1, eg.Q5b_Cutting_with_Gastrostomy.notna()
    lin += ["## 2. Qué criterio dispara la etiqueta de gastrostomía (primera visita que cumple)",
            "| Criterio en la visita del evento | Pacientes |", "|---|---|",
            f"| Q3 <= 1 sin Q5b informado | {int((q3b & ~q5b).sum()):,} |",
            f"| Q5b informado con Q3 > 1 | {int((~q3b & q5b).sum()):,} |",
            f"| Ambos | {int((q3b & q5b).sum()):,} |", ""]

    # 3. Rebotes tras el evento (regla de estado absorbente)
    def rebotes(col_dia, cumple):
        x = vis.merge(info[[col_dia]], left_on="subject_id", right_index=True)
        post = x[x.dia > x[col_dia]]
        reb = post[~cumple(post)]
        return post.subject_id.nunique(), reb.subject_id.nunique(), len(post), len(reb)

    gp, gr, gv, gvr = rebotes("dia_gastro", lambda d: (d.Q3_Swallowing <= 1) |
                              d.Q5b_Cutting_with_Gastrostomy.notna())
    vp, vr, vv, vvr = rebotes("dia_vni", lambda d: (d.R_3_Respiratory_Insufficiency <= 3) |
                              d.R_3_Respiratory_Insufficiency.isna())
    lin += ["## 3. Rebotes tras el evento",
            "Regla de **estado absorbente**: el evento es la primera visita que cumple el criterio; "
            "los rebotes posteriores (p. ej. Q3 de 1 a 2) se ignoran.", "",
            "| Evento | Pacientes con visitas posteriores | Con algún rebote | Visitas posteriores | Visitas con rebote |",
            "|---|---|---|---|---|",
            f"| Gastrostomía (ni Q3 <= 1 ni Q5b) | {gp:,} | {gr:,} ({100 * gr / max(gp, 1):.0f} %) | {gv:,} | {gvr:,} |",
            f"| VNI (R_3 > 3) | {vp:,} | {vr:,} ({100 * vr / max(vp, 1):.0f} %) | {vv:,} | {vvr:,} |", ""]

    # 4. Días entre la última visita y la muerte
    sin_prev = ev.dia_gastro.isna() & ev.dia_vni.isna() & ev.dia_muerte.notna()
    d = (ev.dia_muerte - ev.dia_ultima_visita)[sin_prev]
    bins = [-np.inf, 0, 30.44, 60.88, 91.32, 182.6, 365.2, np.inf]
    etiquetas = ["<= 0", "1-30", "31-61", "62-91", "92-183", "184-365", "> 365"]
    tabla = pd.cut(d, bins, labels=etiquetas).value_counts().reindex(etiquetas)
    lin += ["## 4. Días entre la última visita ALSFRS y la muerte",
            f"Pacientes de la muestra principal que mueren sin gastrostomía ni VNI previas: {len(d):,}. "
            f"Mediana {d.median():.0f} días (P25 {d.quantile(.25):.0f}, P75 {d.quantile(.75):.0f}).", "",
            "| Días | Pacientes |", "|---|---|"] + \
           [f"| {k} | {v:,} |" for k, v in tabla.items()] + \
           ["", "| Ventana tras la última visita | Muertes contadas como evento |", "|---|---|"] + \
           [f"| {w} días{' (decisión 7, actual)' if w == 30 else ''} | "
            f"{int((d <= w * DIAS_MES / 30).sum()):,} |" for w in (30, 60, 90)] + \
           ["", "Gráfico: `results/histograma_dias_ultima_visita_muerte.png`.", ""]

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(d.clip(upper=730), bins=np.arange(-30, 760, 15), color="#2b6cb0")
    for w in (30, 60, 90):
        ax.axvline(w, color="#c53030", ls="--", lw=1)
    ax.set_xlabel("Días entre la última visita ALSFRS y la muerte (truncado a 730)")
    ax.set_ylabel("Pacientes")
    ax.set_title("Muertes sin gastrostomía ni VNI previas (muestra principal)")
    fig.tight_layout()
    fig.savefig(RES / "histograma_dias_ultima_visita_muerte.png", dpi=120)
    plt.close(fig)
    (DOCS / "comprobaciones_etiquetas.md").write_text("\n".join(lin), encoding="utf-8")
    return sin_r, {w: int((d <= w * DIAS_MES / 30).sum()) for w in (30, 60, 90)}


def main():
    t = time.time()
    RES.mkdir(exist_ok=True)
    vis = pd.read_parquet(PROC / "visitas.parquet")
    ev = pd.read_parquet(PROC / "eventos.parquet")
    ev = ev[ev.muestra_principal].copy()
    vis = vis[vis.muestra_principal].copy()

    L, filas = construir(vis, ev)
    sin_r, muertes = comprobaciones(vis, ev, L)
    filas = filas.drop(columns=["R_3_Respiratory_Insufficiency", "Q3_Swallowing",
                                "Q5b_Cutting_with_Gastrostomy"])
    filas.to_parquet(PROC / "landmarks.parquet", index=False)

    print(f"Landmarks: {len(L):,} de {L.subject_id.nunique():,} pacientes "
          f"(mediana {L.groupby('subject_id').size().median():.0f} por paciente)")
    print(f"Landmarks sin ítems respiratorios (ALSFRS original, R_3 NaN): {sin_r:,} "
          f"({100 * sin_r / len(L):.1f} %)")
    print(f"Filas landmark-mes: {len(filas):,}")
    print("Filas por y: " + ", ".join(f"{k} {v:,}" for k, v in
                                      filas.y.value_counts().sort_index().items()))
    p = filas[filas.primera_visita == 1]
    print("Desde la primera visita (12 meses): " + ", ".join(
        f"{k} {v:,}" for k, v in p.y.value_counts().sort_index().items()))
    print(f"Muertes sin evento previo con ventana 30/60/90 días: "
          f"{muertes[30]} / {muertes[60]} / {muertes[90]}")
    print(f"Guardado: {PROC / 'landmarks.parquet'} y docs/comprobaciones_etiquetas.md "
          f"({time.time() - t:.1f} s)")


if __name__ == "__main__":
    main()

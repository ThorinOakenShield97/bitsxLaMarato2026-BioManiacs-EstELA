#!/usr/bin/env python3
"""
07_voz_features.py
Características acústicas simples y reproducibles de VOC-ALS con parselmouth (Praat).

Datos: VOC-ALS (Dubbioso et al., 2024, Scientific Data 11:800), descomprimido FUERA del repo en
../Datasets/07Dic2026_Synapse_VOC-ALS_bitsxLaMarató2026/ respecto a la raíz del repo (o VOC_ALS_DIR). Condiciones de uso: solo
investigación no comercial; prohibido redistribuir archivos, metadatos por participante o copias
procesadas. Por eso la salida por persona va SOLO a data/processed/ (ignorado por git).

Por cada grabación (8 tareas: vocales /a e i o u/ y sílabas /pa ta ka/):
  F0 media y desviación (Hz), jitter local, shimmer local, HNR (dB) — receta Praat estándar.
En las sílabas, además: velocidad de repetición (sílabas/s, tramos sonoros) y su
irregularidad (coeficiente de variación de los intervalos entre sílabas).

Compara las características calculadas con las que trae VOC-ALS (Spearman y diferencia mediana).
Salidas: data/processed/voz_features.parquet (una fila por persona),
         results/voz_concordancia.csv (solo estadísticos agregados).
"""
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import parselmouth
from parselmouth.praat import call
from scipy.stats import spearmanr

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_DAVID_CLAUDE_OPUS/
REPO = RAIZ.parent
VOZ = Path(os.environ.get(
    "VOC_ALS_DIR", str(REPO / "../Datasets/07Dic2026_Synapse_VOC-ALS_bitsxLaMarató2026"))).expanduser()
PROC = RAIZ / "data/processed"
RES = RAIZ / "results"

TAREAS = {"phonationA": "A", "phonationE": "E", "phonationI": "I", "phonationO": "O",
          "phonationU": "U", "rhythmPA": "PA", "rhythmTA": "TA", "rhythmKA": "KA"}
F0_MIN, F0_MAX = 75, 500          # Hz (receta Praat habitual)
PASO_PITCH = 0.005                # s
TRAMO_MIN = 0.03                  # s: duración mínima de un tramo sonoro (sílaba)
HUECO_MIN = 0.01                  # s: huecos sordos más cortos se consideran la misma sílaba


def medidas_praat(snd):
    pitch = call(snd, "To Pitch", 0.0, F0_MIN, F0_MAX)
    harm = call(snd, "To Harmonicity (cc)", 0.01, F0_MIN, 0.1, 1.0)
    pp = call(snd, "To PointProcess (periodic, cc)", F0_MIN, F0_MAX)
    return {"meanF0Hz": call(pitch, "Get mean", 0, 0, "Hertz"),
            "stdevF0Hz": call(pitch, "Get standard deviation", 0, 0, "Hertz"),
            "HNR": call(harm, "Get mean", 0, 0),
            "localJitter": call(pp, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3),
            "localShimmer": call([snd, pp], "Get shimmer (local)", 0, 0, 0.0001, 0.02, 1.3, 1.6)}


def velocidad_silabas(snd):
    """Sílabas/s contando tramos sonoros (cada /pa/ /ta/ /ka/ = una vocal sonora separada por una
    consonante sorda). Se eligió frente a los picos de intensidad porque es estable con distintos
    parámetros (los picos daban de 1,7 a 6,6 sílabas/s en el mismo audio según el ajuste)."""
    f0 = call(snd, "To Pitch", PASO_PITCH, F0_MIN, F0_MAX).selected_array["frequency"]
    sonoro = np.concatenate([[False], f0 > 0, [False]])
    ini = np.flatnonzero(~sonoro[:-1] & sonoro[1:])
    fin = np.flatnonzero(sonoro[:-1] & ~sonoro[1:])
    tramos = []
    for a, b in zip(ini, fin):                       # une tramos separados por huecos mínimos
        if tramos and (a - tramos[-1][1]) * PASO_PITCH < HUECO_MIN:
            tramos[-1] = (tramos[-1][0], b)
        else:
            tramos.append((a, b))
    tramos = [(a, b) for a, b in tramos if (b - a) * PASO_PITCH >= TRAMO_MIN]
    if len(tramos) < 3:
        return {"rate": np.nan, "irregularidad": np.nan, "n_silabas": len(tramos)}
    tc = np.array([(a + b) / 2 * PASO_PITCH for a, b in tramos])
    inter = np.diff(tc)
    return {"rate": (len(tc) - 1) / (tc[-1] - tc[0]),
            "irregularidad": inter.std() / inter.mean(), "n_silabas": len(tc)}


def main():
    t0 = time.time()
    clin = pd.read_excel(VOZ / "VOC-ALS.xlsx", sheet_name="VOC-ALS_Data", header=1)
    clin = clin.dropna(subset=["ID"])
    clin.columns = [c.strip() for c in clin.columns]
    for c in clin.columns:
        if c not in ("ID", "Sex", "Category", "OnsetRegion", "Therapy", "GeneticTest",
                     "Revised_ElEscorial_Criteria", "KingClinicalStage"):
            clin[c] = pd.to_numeric(clin[c], errors="coerce")
    for c in ("ID", "Sex", "Category", "OnsetRegion", "Therapy", "GeneticTest",
              "Revised_ElEscorial_Criteria", "KingClinicalStage"):
        clin[c] = clin[c].astype(str).str.strip()      # tipos mezclados (p. ej. 3 y "4A/B")
    clin["bulbar"] = (clin["ALSFRS-R_SpeechSubscore"] + clin["ALSFRS-R_SalivationSubscore"]
                      + clin["ALSFRS-R_SwallowingSubscore"])

    filas, fallos = [], []
    for pid in clin.ID:
        fila = {"ID": pid}
        for tarea, suf in TAREAS.items():
            f = VOZ / f"{pid}_{tarea}.wav"
            if not f.exists():
                fallos.append(f.name)
                continue
            snd = parselmouth.Sound(str(f))
            for k, val in medidas_praat(snd).items():
                fila[f"{k}_{suf}_praat"] = val
            fila[f"duracion_{suf}"] = snd.get_total_duration()
            if tarea.startswith("rhythm"):
                for k, val in velocidad_silabas(snd).items():
                    fila[f"{k}_{suf}"] = val
        filas.append(fila)
    feat = pd.DataFrame(filas)
    df = clin.merge(feat, on="ID")

    # Concordancia con las características de VOC-ALS (agregado)
    conc = []
    for suf in TAREAS.values():
        for k in ["meanF0Hz", "stdevF0Hz", "HNR", "localJitter", "localShimmer"]:
            a, b = df[f"{k}_{suf}"], df[f"{k}_{suf}_praat"]
            ok = a.notna() & b.notna()
            rho = spearmanr(a[ok], b[ok]).statistic if ok.sum() > 3 else np.nan
            conc.append({"tarea": suf, "caracteristica": k, "n": int(ok.sum()), "spearman": rho,
                         "mediana_vocals": a[ok].median(), "mediana_nuestra": b[ok].median(),
                         "dif_relativa_mediana": float(np.median(np.abs(b[ok] - a[ok]) /
                                                                np.abs(a[ok]).clip(lower=1e-9)))})
    conc = pd.DataFrame(conc)
    conc.to_csv(RES / "voz_concordancia.csv", index=False, float_format="%.4g")
    df.to_parquet(PROC / "voz_features.parquet", index=False)

    print(f"Personas: {len(df)} ({(df.Category == 'ALS').sum()} ELA, {(df.Category == 'HC').sum()} "
          f"controles); grabaciones faltantes: {len(fallos)}")
    print("\nConcordancia con VOC-ALS (Spearman; diferencia relativa mediana):")
    print(conc.pivot(index="caracteristica", columns="tarea", values="spearman")
              .round(3)[list(TAREAS.values())].to_string())
    print(conc.pivot(index="caracteristica", columns="tarea", values="dif_relativa_mediana")
              .round(3)[list(TAREAS.values())].to_string())
    print("\nVelocidad de sílabas (sílabas/s), mediana por grupo:")
    print(df.groupby("Category")[["rate_PA", "rate_TA", "rate_KA"]].median().round(2).to_string())
    print(f"Sin velocidad calculable: " + ", ".join(
        f"{s} {int(df[f'rate_{s}'].isna().sum())}" for s in ["PA", "TA", "KA"]))
    print(f"\nGuardado: {PROC / 'voz_features.parquet'} (por persona, fuera de git), "
          f"{RES / 'voz_concordancia.csv'} ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()

from pathlib import Path

import pandas as pd
import numpy as np

# Datos en ../Datasets respecto a la raíz del repo (este archivo: <repo>/modelo_DAVID_CLAUDE_OPUS/src/)
REPO = Path(__file__).resolve().parent.parent.parent
RUTA = str(REPO / "../Datasets/2026_07_28_PROACT_ALL_FORMS") + "/"

def espaciado(archivo, col_delta, nombre):
    df = pd.read_csv(RUTA + archivo, usecols=["subject_id", col_delta], low_memory=False)
    df[col_delta] = pd.to_numeric(df[col_delta], errors="coerce")
    df = df.dropna().drop_duplicates().sort_values(["subject_id", col_delta])

    df["gap"] = df.groupby("subject_id")[col_delta].diff()
    gaps = df["gap"].dropna()
    gaps = gaps[gaps > 0]

    por_pac = df.groupby("subject_id")[col_delta].agg(["count", "min", "max"])
    seguimiento = por_pac["max"] - por_pac["min"]

    print(f"\n===== {nombre}")
    print(f"Pacientes: {len(por_pac)} | visitas: {len(df)}")
    print(f"Visitas por paciente: mediana {por_pac['count'].median():.0f} "
          f"(P25 {por_pac['count'].quantile(.25):.0f} – P75 {por_pac['count'].quantile(.75):.0f})")
    print(f"Seguimiento (días): mediana {seguimiento.median():.0f} "
          f"(P25 {seguimiento.quantile(.25):.0f} – P75 {seguimiento.quantile(.75):.0f})")
    print(f"Días entre visitas: mediana {gaps.median():.0f} "
          f"(P10 {gaps.quantile(.10):.0f}, P25 {gaps.quantile(.25):.0f}, "
          f"P75 {gaps.quantile(.75):.0f}, P90 {gaps.quantile(.90):.0f})")

    tramos = pd.cut(gaps, [0, 20, 45, 75, 105, 135, 200, np.inf],
                    labels=["<3 sem", "~1 mes", "~2 meses", "~3 meses",
                            "~4 meses", "5-6 meses", ">6 meses"])
    print("Distribución de los intervalos:")
    print((tramos.value_counts(normalize=True).sort_index() * 100).round(1).to_string())

# ALSFRS: separar versión revisada (con R_3) de la original
alsfrs = pd.read_csv(RUTA + "F_PROACT_ALSFRS.csv", low_memory=False)
alsfrs["R_3_Respiratory_Insufficiency"] = pd.to_numeric(
    alsfrs["R_3_Respiratory_Insufficiency"], errors="coerce")
con_r = alsfrs.groupby("subject_id")["R_3_Respiratory_Insufficiency"].apply(lambda s: s.notna().any())
print(f"Pacientes con ALSFRS-R (ítem 12): {con_r.sum()} de {len(con_r)}")

espaciado("F_PROACT_ALSFRS.csv", "ALSFRS_Delta", "ALSFRS (todas las versiones)")
espaciado("F_PROACT_FVC.csv", "Forced_Vital_Capacity_Delta", "FVC")
espaciado("F_PROACT_SVC.csv", "Slow_vital_Capacity_Delta", "SVC")
espaciado("F_PROACT_VITALSIGNS.csv", "Vital_Signs_Delta", "Signos vitales (peso)")
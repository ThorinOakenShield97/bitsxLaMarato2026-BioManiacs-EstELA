#!/usr/bin/env python3
"""
02_tabla_persona_mes.py
Tabla persona-mes para el modelo de riesgos competitivos en tiempo discreto.

Una fila por paciente (muestra_principal) y mes k: intervalo [30.44·k, 30.44·(k+1)) días desde
la entrada, desde el mes basal hasta el mes del primer evento o de la censura (última visita).

Covariables de cada fila (nada del futuro):
  - mes inicial (k_ini, normalmente 0): visita basal = última visita con Delta <= max(1ª visita, 0)
  - k > k_ini: última visita con Delta ESTRICTAMENTE < 30.44·k (nunca la propia visita del evento)
Salida y: 0 sin evento, 1 solo gastrostomía, 2 solo VNI, 3 ambos, 4 muerte (en el mes en que cae
la visita del evento o Death_Days). Tras el primer evento el paciente no aporta filas.

Entrada: data/processed/visitas.parquet, eventos.parquet   Salida: data/processed/persona_mes.parquet
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_DAVID_CLAUDE_OPUS/
PROC = RAIZ / "data/processed"
DIAS_MES = 30.44
COV_ANTIGUA = 90   # días desde la visita usada al inicio del intervalo

COVARIABLES = ["bulbar", "respiratoria", "vc", "vc_tipo", "peso_pct_cambio", "dfs",
               "pend_bulbar", "pend_vc", "edad", "sexo_mujer", "inicio_bulbar",
               "ALSFRS_R_Total", "meses_desde_inicio"]
CATEGORIAS = {0: "sin_evento", 1: "solo_gastrostomia", 2: "solo_vni", 3: "ambos", 4: "muerte"}


def main():
    vis = pd.read_parquet(PROC / "visitas.parquet")
    ev = pd.read_parquet(PROC / "eventos.parquet")
    ev = ev[ev.muestra_principal].copy()
    vis = vis[vis.muestra_principal].copy()

    ev["k_ini"] = np.floor(np.maximum(ev.dia_primera_visita, 0) / DIAS_MES).astype(int)
    ev["k_fin"] = np.floor(ev.dia_evento / DIAS_MES).astype(int)
    malos = ev.k_fin < ev.k_ini
    if malos.any():   # evento antes del mes basal (visitas con Delta negativo): no modelable
        print(f"AVISO: {int(malos.sum())} pacientes con evento antes del mes basal; se descartan")
        ev = ev[~malos]

    # Expandir a persona-mes
    n = (ev.k_fin - ev.k_ini + 1).to_numpy()
    pm = pd.DataFrame({"subject_id": np.repeat(ev.subject_id.to_numpy(), n)})
    pm["k"] = np.concatenate([np.arange(a, b + 1) for a, b in zip(ev.k_ini, ev.k_fin)])
    info = ev.set_index("subject_id")
    pm["k_ini"] = pm.subject_id.map(info.k_ini)
    pm["k_fin"] = pm.subject_id.map(info.k_fin)
    pm["inicio_intervalo"] = pm.k * DIAS_MES

    # Clave de búsqueda con regla estricta (<). En el mes basal: max(1ª visita, 0) + 0,5
    # (los días son enteros, así que "< x + 0,5" equivale a "<= x").
    basal = np.maximum(pm.subject_id.map(info.dia_primera_visita), 0) + 0.5
    pm["clave"] = np.where(pm.k == pm.k_ini, basal, pm.inicio_intervalo)

    cov = vis[["subject_id", "dia"] + COVARIABLES].rename(columns={"dia": "dia_visita_cov"})
    pm = pd.merge_asof(pm.sort_values("clave"), cov.sort_values("dia_visita_cov"),
                       left_on="clave", right_on="dia_visita_cov", by="subject_id",
                       direction="backward", allow_exact_matches=False)
    pm = pm.sort_values(["subject_id", "k"]).reset_index(drop=True)
    assert pm.dia_visita_cov.notna().all(), "filas sin visita previa"

    pm["dias_desde_visita"] = np.maximum(pm.inicio_intervalo - pm.dia_visita_cov, 0)
    pm["covariables_antiguas"] = (pm.dias_desde_visita > COV_ANTIGUA).astype(int)
    pm["mes_desde_entrada"] = pm.k

    # Salida
    cod = pm.subject_id.map(info.primer_evento_cod)
    pm["y"] = np.where(pm.k == pm.k_fin, cod, 0).astype(int)

    # Control de fugas: la visita usada nunca es posterior/igual a la del evento ALSFRS
    dia_ev = pm.subject_id.map(info.dia_evento)
    assert (pm.loc[pm.y > 0, "dia_visita_cov"] < dia_ev[pm.y > 0]).all(), "fuga de información"

    pm = pm.drop(columns=["clave", "k_ini", "k_fin"])
    pm.to_parquet(PROC / "persona_mes.parquet", index=False)

    # Resumen y comprobación contra 01
    print(f"Filas persona-mes: {len(pm):,} | pacientes: {pm.subject_id.nunique():,}")
    print(f"Meses por paciente: mediana {pm.groupby('subject_id').size().median():.0f}")
    print(f"Filas con covariables antiguas (> {COV_ANTIGUA} días): "
          f"{pm.covariables_antiguas.sum():,} ({100 * pm.covariables_antiguas.mean():.1f} %)")
    esperado = ev.primer_evento_cod.value_counts()
    print("\nFilas por categoría de y   (primeros eventos en 01)")
    ok = True
    for c, nombre in CATEGORIAS.items():
        obs = int((pm.y == c).sum())
        ref = int(esperado.get(c, 0)) if c else None
        txt = f"   [{ref:,}]" if ref is not None else ""
        if ref is not None and ref != obs:
            ok = False
        print(f"  {c} {nombre:<18} {obs:>8,}{txt}")
    print(f"  censurados (sin fila con y > 0): {int(esperado.get(0, 0)):,}")
    print("Cuadra con 01: " + ("SÍ" if ok else "NO"))
    print(f"\nGuardado: {PROC / 'persona_mes.parquet'}")


if __name__ == "__main__":
    main()

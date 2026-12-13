#!/usr/bin/env python3
"""
crear_sintetico.py — Genera un CSV SINTÉTICO de prueba con el formato de validar.py.

Trayectorias simuladas (no proceden de ningún dato real): pérdida de función bulbar,
respiratoria y motora a ritmos aleatorios, visitas cada ~4 meses (como ASSESS ALL ALS), capacidad
vital y peso con ruido, dispositivos (sonda, VNI) poco después de cruzar los umbrales del ALSFRS-R
y muertes. Sirve solo para comprobar que el circuito funciona, no para medir rendimiento.

    python crear_sintetico.py  ->  datos_sinteticos/sintetico.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
N_PACIENTES = 600
SEMILLA = 2026


def main():
    rng = np.random.default_rng(SEMILLA)
    filas = []
    for i in range(N_PACIENTES):
        pid = f"SINT{i:04d}"
        edad = int(rng.integers(35, 80))
        sexo = rng.choice(["mujer", "hombre"])
        inicio = rng.choice(["bulbar", "no_bulbar", "desconocido"], p=[0.3, 0.65, 0.05])
        m0 = None if rng.random() < 0.05 else float(np.round(rng.uniform(6, 48), 1))
        v_b = rng.gamma(2, 0.12) * (1.8 if inicio == "bulbar" else 0.8)     # puntos/mes
        v_r = rng.gamma(2, 0.08) * (0.7 if inicio == "bulbar" else 1.3)
        v_m = rng.gamma(2, 0.25)
        b0, r0, m_0 = rng.uniform(8, 12), rng.uniform(9, 12), rng.uniform(14, 24)
        vc0, w0 = rng.uniform(60, 110), rng.uniform(50, 95)
        tipo = "SVC" if rng.random() < 0.7 else "FVC"
        unidad = "kg" if rng.random() < 0.9 else "lb"
        n_vis = int(rng.integers(2, 7))
        dia_muerte = float(rng.uniform(60, 900)) if rng.random() < 0.25 else None
        dg = dv = None
        dia = 0.0
        for k in range(n_vis):
            if dia_muerte is not None and dia > dia_muerte:
                break
            mes = dia / 30.44
            b = max(0.0, b0 - v_b * mes + rng.normal(0, 0.5))
            r = max(0.0, r0 - v_r * mes + rng.normal(0, 0.4))
            mo = max(0.0, m_0 - v_m * mes + rng.normal(0, 1))
            q3 = int(np.clip(round(b / 3 + rng.normal(0, 0.3)), 0, 4))
            q1 = int(np.clip(round(b / 3), 0, 4)); q2 = int(np.clip(round(b - q1 - q3), 0, 4))
            q12 = 4 if r > 8 else int(np.clip(round(r / 3), 0, 4))
            q10 = int(np.clip(round((r - q12) / 2), 0, 4)); q11 = int(np.clip(round(r - q12 - q10), 0, 4))
            mot = [int(np.clip(round(mo / 6 + rng.normal(0, 0.3)), 0, 4)) for _ in range(6)]
            fila = {"id": pid, "dia": round(dia), "edad": edad, "sexo": sexo, "inicio": inicio,
                    "meses_inicio_primera": m0, "q1": q1, "q2": q2, "q3": q3, "q4": mot[0],
                    "q5a": mot[1] if dg is None else None, "q5b": mot[1] if dg is not None else None,
                    "q6": mot[2], "q7": mot[3], "q8": mot[4], "q9": mot[5],
                    "q10": q10, "q11": q11, "q12": q12, "gastrostomia": int(dg is not None),
                    "vni": int(dv is not None),
                    "vc": round(float(np.clip(vc0 - 1.6 * v_r * 10 * mes + rng.normal(0, 4), 12, 150)), 1),
                    "vc_tipo": tipo, "peso": round(float((w0 * (1 - 0.004 * v_b * mes)) * (2.20462 if unidad == "lb" else 1)), 1),
                    "peso_unidad": unidad}
            if q3 <= 1 and dg is None:
                dg = dia + float(rng.integers(5, 40))
            if q12 <= 3 and dv is None:
                dv = dia + float(rng.integers(5, 40))
            filas.append(fila)
            dia += float(rng.integers(100, 140))      # ~4 meses
        for f in filas:
            if f["id"] == pid:
                f.update(dia_muerte=None if dia_muerte is None else round(dia_muerte),
                         dia_gastrostomia_dispositivo=None if dg is None else round(dg),
                         dia_vni_dispositivo=None if dv is None else round(dv))
    out = AQUI / "datos_sinteticos"; out.mkdir(exist_ok=True)
    pd.DataFrame(filas).to_csv(out / "sintetico.csv", index=False)
    print(f"{len(filas)} registros de {N_PACIENTES} pacientes SINTÉTICOS -> {out / 'sintetico.csv'}")


if __name__ == "__main__":
    main()

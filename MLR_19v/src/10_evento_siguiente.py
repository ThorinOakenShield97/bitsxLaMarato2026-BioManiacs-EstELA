#!/usr/bin/env python3
"""
10_evento_siguiente.py
Fase 3 del modelo final (DESCRIPTIVO, sin modelo ajustado): ¿qué viene después?
No hay eventos suficientes para ajustar modelos del evento siguiente (>= 100 por causa): muertes
con la decisión 7 = 69 tras la gastrostomía y 83 tras la VNI.

Incidencia acumulada de Aalen-Johansen desde el primer evento, en pacientes con ALSFRS-R:
  - desde la gastrostomía (solo gastrostomía como primer evento) -> VNI / muerte
  - desde la VNI (solo VNI como primer evento)                 -> gastrostomía / muerte
Tiempo 0 = día de la visita del primer evento. Siguiente evento fechado en su visita; muerte con
la decisión 7 (<= 30,44 días tras la última visita ALSFRS y sin el otro evento antes); si no,
censura en la última visita. La muerte NO se trata como censura (riesgo competitivo).
Global y por inicio bulbar / no bulbar, a 6 y 12 meses.

Salidas: results/evento_siguiente.md, results/evento_siguiente.png, y la clave "evento_siguiente"
(solo cifras agregadas) en results/modelo_coeficientes.json. Ejecutar DESPUÉS de 03.
"""
import json
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lifelines import AalenJohansenFitter

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_FINAL/
PROC, RES = RAIZ / "data/processed", RAIZ / "results"
DIAS_MES = 30.44
H = (6, 12)


def cohorte(ev, desde):
    """desde = 'gastro' o 'vni'. Devuelve DataFrame con T (meses), E (0 cens., 1 otro tto., 2 muerte)."""
    a, b = ("dia_gastro", "dia_vni") if desde == "gastro" else ("dia_vni", "dia_gastro")
    d = ev[ev.tiene_alsfrs_r.eq(1) & ev[a].notna() & (ev[b].isna() | (ev[b] > ev[a]))].copy()
    otro = d[b].notna()
    muerte = (~otro & d.dia_muerte.notna()
              & (d.dia_muerte <= d.dia_ultima_visita + DIAS_MES) & (d.dia_muerte >= d[a]))
    fin = np.select([otro, muerte], [d[b], d.dia_muerte], default=d.dia_ultima_visita)
    d["T"] = np.maximum(fin - d[a], 0) / DIAS_MES
    d["E"] = np.select([otro, muerte], [1, 2], default=0)
    return d


def aj(d, evento):
    if (d.E == evento).sum() == 0:
        return pd.Series([0.0], index=[0.0])
    f = AalenJohansenFitter(calculate_variance=False, seed=42)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f.fit(d["T"], d["E"], event_of_interest=evento)
    return f.cumulative_density_.iloc[:, 0]


def en(curva, h):
    c = curva[curva.index <= h]
    return float(c.iloc[-1]) if len(c) else 0.0


def main():
    ev = pd.read_parquet(PROC / "eventos.parquet")
    # Sitio de inicio desde ALSHISTORY con la misma función de 01 (visitas.parquet no incluye a
    # los excluidos por evento en la primera visita, que sí entran aquí)
    import importlib.util
    spec = importlib.util.spec_from_file_location("prep", RAIZ / "src/01_preparar_datos.py")
    prep = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prep)
    pac, _ = prep.cargar_paciente()
    ev["inicio"] = ev.subject_id.map(pac.inicio_bulbar).fillna("desconocido")
    resultados, curvas = {}, {}
    nombres = {"gastro": ("gastrostomía", "VNI"), "vni": ("VNI", "gastrostomía")}
    for desde in ("gastro", "vni"):
        d = cohorte(ev, desde)
        for grupo, sel in [("todos", np.ones(len(d), bool)), ("inicio_bulbar", d.inicio == "bulbar"),
                           ("inicio_no_bulbar", d.inicio == "no_bulbar")]:
            dg = d[np.asarray(sel)]
            c_otro, c_muerte = aj(dg, 1), aj(dg, 2)
            curvas[(desde, grupo)] = (c_otro, c_muerte)
            resultados.setdefault(desde, {})[grupo] = {
                "n": int(len(dg)), "eventos_otro": int((dg.E == 1).sum()),
                "muertes": int((dg.E == 2).sum()),
                **{f"{k}_{h}m": en(c, h) for h in H for k, c in
                   [("otro_tratamiento", c_otro), ("muerte", c_muerte)]}}
    # Gráfico
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    estilos = {"todos": "-", "inicio_bulbar": "--", "inicio_no_bulbar": ":"}
    for ax, desde in zip(axes, ("gastro", "vni")):
        ini, otro = nombres[desde]
        for grupo, ls in estilos.items():
            c_otro, c_muerte = curvas[(desde, grupo)]
            et = {"todos": "todos", "inicio_bulbar": "inicio bulbar", "inicio_no_bulbar": "inicio no bulbar"}[grupo]
            ax.step(c_otro.index, 100 * c_otro.values, where="post", color="#1E3A8A", ls=ls,
                    label=f"{otro} · {et}")
            ax.step(c_muerte.index, 100 * c_muerte.values, where="post", color="#64748B", ls=ls,
                    label=f"muerte · {et}")
        ax.set_xlim(0, 12)
        ax.set_xticks([0, 3, 6, 9, 12])
        ax.set_title(f"Desde la {ini} (n = {resultados[desde]['todos']['n']})")
        ax.set_xlabel("Meses desde el primer evento")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("Incidencia acumulada (%) · Aalen-Johansen")
    axes[0].legend(fontsize=7)
    fig.suptitle("Evento siguiente (descriptivo; no es un modelo predictivo)")
    fig.tight_layout()
    fig.savefig(RES / "evento_siguiente.png", dpi=120)
    plt.close(fig)

    # Markdown
    lin = ["# Evento siguiente (descriptivo)", "",
           "Generado por `src/10_evento_siguiente.py`. **No es un modelo predictivo:** no hay eventos "
           "suficientes para ajustar modelos del evento siguiente con nuestro criterio (>= 100 por "
           "causa; muertes con la decisión 7: 69 tras la gastrostomía y 83 tras la VNI). Son "
           "incidencias acumuladas de Aalen-Johansen desde el primer evento, con la muerte como riesgo "
           "competitivo (no como censura), en pacientes con ALSFRS-R.", "",
           "| Desde | Grupo | n | Otro tratamiento a 6 m | a 12 m | Muerte a 6 m | a 12 m | Eventos (otro / muerte) |",
           "|---|---|---|---|---|---|---|---|"]
    for desde in ("gastro", "vni"):
        ini, otro = nombres[desde]
        for grupo, r in resultados[desde].items():
            lin.append(f"| {ini} → {otro} / muerte | {grupo.replace('_', ' ')} | {r['n']:,} | "
                       f"{100 * r['otro_tratamiento_6m']:.1f} % | {100 * r['otro_tratamiento_12m']:.1f} % | "
                       f"{100 * r['muerte_6m']:.1f} % | {100 * r['muerte_12m']:.1f} % | "
                       f"{r['eventos_otro']} / {r['muertes']} |")
    lin += ["", "Gráfico: `results/evento_siguiente.png`.", "",
            "Límites: el evento siguiente se fecha en la visita en que se detecta; la muerte solo "
            "cuenta si ocurre <= 30 días tras la última visita, así que está infraestimada; tiempo 0 "
            "= visita del primer evento (que ya se detecta con retraso). Son tratamientos recibidos "
            "en ensayos clínicos.", ""]
    (RES / "evento_siguiente.md").write_text("\n".join(lin), encoding="utf-8")

    # JSON de la app: solo cifras agregadas
    ruta = RES / "modelo_coeficientes.json"
    js = json.load(open(ruta, encoding="utf-8"))
    js["evento_siguiente"] = {"descriptivo": True,
                              "nota": "Incidencia acumulada (Aalen-Johansen) desde el primer evento; "
                                      "no es un modelo predictivo; muerte con la decisión 7.",
                              "desde_gastrostomia": resultados["gastro"],
                              "desde_vni": resultados["vni"]}
    json.dump(js, open(ruta, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("\n".join(lin[6:6 + 6]))
    print("Guardado: results/evento_siguiente.md/.png y clave 'evento_siguiente' en el JSON")


if __name__ == "__main__":
    main()

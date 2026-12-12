#!/usr/bin/env python3
"""
06_utilidad_clinica.py
Utilidad clínica del modelo landmark: curvas de decisión (beneficio neto, Vickers) con censura y
riesgos competitivos, usando las predicciones fuera de fold de 03 (landmark = primera visita).

Beneficio neto a un umbral pt (H = horizonte):
  NB(pt) = P(riesgo >= pt) · [ CIF_AJ(H | riesgo >= pt) − (1 − CIF_AJ(H | riesgo >= pt)) · pt/(1−pt) ]
con CIF_AJ = incidencia acumulada observada (Aalen-Johansen) del evento de interés en ese grupo,
tratando las otras causas como riesgos competitivos y respetando la censura.
"Actuar en todos": CIF_AJ(H) − (1 − CIF_AJ(H)) · pt/(1−pt). "En ninguno": 0.

Decisiones:
  a) Plantear la gastrostomía ya, según P(respiración antes o a la vez) a 6 y 12 meses.
  b) Derivar a valoración respiratoria/VNI, según P(solo VNI + ambos) a 6 meses.
Reglas clínicas simples de comparación (en la primera visita):
  a) bulbar <= 6 o capacidad vital < 50 %;  b) capacidad vital < 50 %.
  (capacidad vital = FVC% o, si no hay, SVC%; ausente = regla no cumplida por esa vía)

Entrada: data/processed/landmarks.parquet, predicciones_cv.parquet
Salida:  results/utilidad.md, results/utilidad_curva_decision.png
"""
import importlib.util
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_DAVID_CLAUDE_OPUS/
PROC = RAIZ / "data/processed"
RES = RAIZ / "results"

_spec = importlib.util.spec_from_file_location("modelo_landmark", RAIZ / "src/03_modelo_landmark.py")
lm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lm)
aj_cif = lm.mens.aj_cif

UMBRALES = np.round(np.arange(0.05, 0.501, 0.01), 2)
UMBRALES_TABLA = [0.10, 0.20, 0.30]
MIN_EVENTOS = 20
MARGEN_NB = 0.005   # ventaja mínima (0,5 pacientes bien atendidos por cada 100) para decir "mejor"
CODS_RESP = [2, 3]   # solo VNI + ambos = respiración antes o a la vez


def regla_a(L):
    return ((L.bulbar <= 6) | (L.vc < 50)).to_numpy()


def regla_b(L):
    return (L.vc < 50).to_numpy()


DECISIONES = [
    {"id": "a6", "titulo": "a) Plantear la gastrostomía ya · 6 meses",
     "score": "p_respiracion_antes_o_a_la_vez_6m", "H": 6, "cods": CODS_RESP,
     "regla": regla_a, "regla_txt": "bulbar <= 6 o capacidad vital < 50 %",
     "evento_txt": "respiración antes o a la vez que la nutrición (VNI sola o con gastrostomía)"},
    {"id": "a12", "titulo": "a) Plantear la gastrostomía ya · 12 meses",
     "score": "p_respiracion_antes_o_a_la_vez_12m", "H": 12, "cods": CODS_RESP,
     "regla": regla_a, "regla_txt": "bulbar <= 6 o capacidad vital < 50 %",
     "evento_txt": "respiración antes o a la vez que la nutrición (VNI sola o con gastrostomía)"},
    {"id": "b6", "titulo": "b) Derivar a valoración respiratoria/VNI · 6 meses",
     "score": "p_respiracion_antes_o_a_la_vez_6m", "H": 6, "cods": CODS_RESP,
     "regla": regla_b, "regla_txt": "capacidad vital < 50 %",
     "evento_txt": "VNI (sola o con gastrostomía) como primer evento"},
]


def cargar():
    filas = pd.read_parquet(PROC / "landmarks.parquet")
    L = filas.drop_duplicates("landmark_id").drop(columns=["s", "y"])
    pred = pd.read_parquet(PROC / "predicciones_cv.parquet")
    L = L.merge(pred.drop(columns=["subject_id", "t0", "primera_visita"]), on="landmark_id")
    return L[L.primera_visita == 1].reset_index(drop=True)


def grupo(L, sel, cods, H):
    """Proporción del grupo, CIF observada (AJ) y nº de eventos observados dentro de H."""
    T, E = L.s_evento.to_numpy(), L.cod.to_numpy()
    n_ev = int((sel & np.isin(E, cods) & (T <= H)).sum())
    cif = aj_cif(T[sel], E[sel], cods, H) if sel.any() else np.nan
    return sel.mean(), cif, n_ev


def beneficio_neto(prop, cif, pt):
    if prop == 0:
        return 0.0
    return prop * (cif - (1 - cif) * pt / (1 - pt))


def curvas(L, d):
    sc = L[d["score"]].to_numpy()
    _, cif_all, _ = grupo(L, np.ones(len(L), bool), d["cods"], d["H"])
    p_r, cif_r, ev_r = grupo(L, d["regla"](L), d["cods"], d["H"])
    filas = []
    for pt in UMBRALES:
        p_m, cif_m, ev_m = grupo(L, sc >= pt, d["cods"], d["H"])
        filas.append({"pt": pt, "modelo": beneficio_neto(p_m, cif_m, pt), "eventos_grupo": ev_m,
                      "prop_grupo": p_m, "todos": beneficio_neto(1, cif_all, pt),
                      "regla": beneficio_neto(p_r, cif_r, pt)})
    return pd.DataFrame(filas), cif_all, (p_r, cif_r, ev_r)


def por_100(L, d):
    """Tabla por cada 100 pacientes para los umbrales y la regla clínica."""
    sc = L[d["score"]].to_numpy()
    _, cif_all, _ = grupo(L, np.ones(len(L), bool), d["cods"], d["H"])
    filas = []
    opciones = [(f"Modelo, umbral {int(100 * t)} %", sc >= t) for t in UMBRALES_TABLA]
    opciones.append((f"Regla: {d['regla_txt']}", d["regla"](L)))
    for nombre, sel in opciones:
        p, cif_in, ev = grupo(L, sel, d["cods"], d["H"])
        _, cif_out, _ = grupo(L, ~sel, d["cods"], d["H"])
        planteados = 100 * p
        con_evento = planteados * cif_in
        escapan = 100 * (1 - p) * cif_out
        filas.append({"estrategia": nombre, "planteados": planteados, "con_evento": con_evento,
                      "sin_evento": planteados - con_evento, "escapan": escapan,
                      "total_eventos": 100 * cif_all,
                      "sensibilidad": con_evento / (con_evento + escapan) if con_evento + escapan else np.nan,
                      "eventos_obs_grupo": ev})
    return pd.DataFrame(filas)


def grafico(res, ruta):
    fig, axes = plt.subplots(1, len(res), figsize=(6 * len(res), 4.8))
    for ax, (d, cur, cif_all, _) in zip(axes, res):
        x = 100 * cur.pt
        ok = cur.eventos_grupo >= MIN_EVENTOS
        ax.plot(x, cur.todos, color="#718096", lw=1.5, label="Actuar en todos")
        ax.axhline(0, color="#1a202c", lw=1, label="En ninguno")
        ax.plot(x, cur.regla, color="#d69e2e", lw=1.8, ls="-.", label=f"Regla: {d['regla_txt']}")
        ax.plot(x[ok], cur.modelo[ok], color="#2b6cb0", lw=2.2, label="Modelo landmark")
        if (~ok).any():
            ax.plot(x[~ok], cur.modelo[~ok], color="#2b6cb0", lw=1.2, ls=":",
                    label=f"Modelo (< {MIN_EVENTOS} eventos en el grupo)")
        top = max(cur.modelo.max(), cur.todos.max(), cur.regla.max(), 0.01)
        ax.set_ylim(-0.02, top * 1.15)
        ax.set_xlim(5, 50)
        ax.set_title(d["titulo"], fontsize=11)
        ax.set_xlabel("Umbral de riesgo para actuar (%)")
        ax.set_ylabel("Beneficio neto (casos bien atendidos por paciente)")
        ax.legend(fontsize=8)
    fig.suptitle("Curvas de decisión · landmark = primera visita · predicciones fuera de fold "
                 "(CV 5 folds) · incidencia observada con Aalen-Johansen", fontsize=10)
    fig.tight_layout()
    fig.savefig(ruta, dpi=120)
    plt.close(fig)


def rango_mejor(cur):
    """Umbrales (con >= MIN_EVENTOS) en que el modelo supera por >= MARGEN_NB a la mejor de las
    alternativas (todos, ninguno, regla)."""
    mejor_alt = np.maximum(cur[["todos", "regla"]].max(axis=1), 0)
    m = (cur.modelo - mejor_alt >= MARGEN_NB) & (cur.eventos_grupo >= MIN_EVENTOS)
    if not m.any():
        return None
    pts = 100 * cur.pt[m]
    return int(pts.min()), int(pts.max()), int(m.sum())


def tabla_md(t):
    lin = ["| Estrategia | Se plantea a | De ellos, con el evento | De ellos, sin el evento | "
           "Casos que se escapan | Sensibilidad |", "|---|---|---|---|---|---|"]
    for r in t.itertuples():
        lin.append(f"| {r.estrategia} | {r.planteados:.0f} | {r.con_evento:.1f} | "
                   f"{r.sin_evento:.1f} | {r.escapan:.1f} | {100 * r.sensibilidad:.0f} % |")
    return "\n".join(lin)


def main():
    L = cargar()
    sin_vc = L.vc.isna().to_numpy()
    n_sin_vc_a = int((sin_vc & ~(L.bulbar <= 6).to_numpy()).sum())
    print(f"Primera visita: {len(L):,} pacientes; sin capacidad vital: {int(sin_vc.sum()):,}")

    res = []
    for d in DECISIONES:
        cur, cif_all, regla = curvas(L, d)
        res.append((d, cur, cif_all, regla))
    grafico(res, RES / "utilidad_curva_decision.png")

    md = ["# Utilidad clínica: curvas de decisión", "",
          "Generado por `src/06_utilidad_clinica.py`. Predicciones fuera de fold del modelo landmark "
          "(CV 5 folds por paciente; `03_modelo_landmark.py`), landmark = primera visita "
          f"({len(L):,} pacientes de la muestra principal).", "",
          "## Método",
          "- **Beneficio neto** a un umbral pt: NB = P(riesgo >= pt) · [CIF(H | riesgo >= pt) − "
          "(1 − CIF(H | riesgo >= pt)) · pt/(1 − pt)]. CIF = incidencia acumulada observada con "
          "Aalen-Johansen en ese grupo (respeta la censura y trata las otras causas como riesgos "
          "competitivos; no se usa una etiqueta binaria). \"Actuar en todos\" usa la CIF de toda la "
          "muestra; \"en ninguno\" = 0.",
          "- El umbral pt expresa cuánto pesa una actuación innecesaria frente a una necesaria: "
          "actuar a partir de un 20 % equivale a aceptar 4 actuaciones innecesarias por cada una "
          "útil (0,20/0,80 = 1/4).",
          f"- En la curva, los umbrales donde el grupo \"riesgo >= pt\" tiene menos de {MIN_EVENTOS} "
          "eventos observados se dibujan con línea punteada: son ruido y no deben interpretarse "
          "(en este análisis no hay ninguno entre el 5 % y el 50 %).",
          "- Se dice que el modelo es \"mejor\" solo si su beneficio neto supera al de la mejor "
          "alternativa en al menos 0,005 (0,5 pacientes bien atendidos por cada 100); por debajo "
          "la diferencia es despreciable.",
          "- **Reglas clínicas simples** (primera visita): (a) bulbar <= 6 o capacidad vital < 50 %; "
          "(b) capacidad vital < 50 %. Capacidad vital = FVC% o, si no hay, SVC%.",
          "- **Ojo:** a 6 meses, P(respiración antes o a la vez) y P(solo VNI + ambos) son la "
          "misma cantidad, así que la curva del modelo es idéntica en (a) 6 meses y (b); cambian la "
          "decisión clínica que se toma y la regla con la que se compara.",
          f"- Pacientes sin capacidad vital en la primera visita: {int(sin_vc.sum()):,} "
          f"({100 * sin_vc.mean():.0f} %). En la regla cuentan como \"no cumple\" por esa vía; en la "
          f"regla (a) afecta a {n_sin_vc_a:,} pacientes (los que además tienen bulbar > 6) y en la "
          f"(b) a los {int(sin_vc.sum()):,}. Las tablas se repiten excluyéndolos.", "",
          "Gráfico: `results/utilidad_curva_decision.png`.", ""]

    resumen = {}
    for d, cur, cif_all, (p_r, cif_r, ev_r) in res:
        t_todos = por_100(L, d)
        t_con_vc = por_100(L[~sin_vc].reset_index(drop=True), d)
        rb = rango_mejor(cur)
        resumen[d["id"]] = (rb, t_todos, cur)
        sel = cur[cur.pt.isin(UMBRALES_TABLA)]
        md += [f"## {d['titulo']}",
               f"Evento: {d['evento_txt']} en {d['H']} meses. Incidencia observada en toda la "
               f"muestra: {100 * cif_all:.1f} %.", "",
               "| Umbral | Beneficio neto modelo | Actuar en todos | Regla clínica | Eventos en el grupo |",
               "|---|---|---|---|---|"]
        for r in sel.itertuples():
            md.append(f"| {100 * r.pt:.0f} % | {r.modelo:.4f} | {r.todos:.4f} | {r.regla:.4f} | "
                      f"{r.eventos_grupo}{' (pocos)' if r.eventos_grupo < MIN_EVENTOS else ''} |")
        md += ["", ("El modelo supera en al menos 0,5 pacientes bien atendidos por cada 100 a la mejor "
                    "alternativa (actuar en todos, en ninguno o la regla) entre umbrales del "
                    f"{rb[0]} % y el {rb[1]} % (todos con >= {MIN_EVENTOS} eventos en el grupo)."
                    if rb else "El modelo no supera a la vez a todas las alternativas en ningún umbral "
                               f"con >= {MIN_EVENTOS} eventos."), "",
               "**Por cada 100 pacientes** (todos):", "", tabla_md(t_todos), "",
               f"**Por cada 100 pacientes, excluyendo a los {int(sin_vc.sum()):,} sin capacidad vital:**",
               "", tabla_md(t_con_vc), "",
               "\"Se plantea a\" = pacientes por encima del umbral (o que cumplen la regla); \"con el "
               "evento\" y \"casos que se escapan\" = incidencia observada (Aalen-Johansen) dentro y "
               "fuera del grupo, en el horizonte; sensibilidad = proporción de los eventos que caen "
               "dentro del grupo.", ""]
        print(f"\n{d['titulo']}: mejor que las alternativas en {rb}")
        print(t_todos.round(1).to_string(index=False))

    md.append(conclusion(resumen, n_sin_vc_a, sin_vc))
    md.append(aviso())
    (RES / "utilidad.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\nGuardado: {RES / 'utilidad.md'}, {RES / 'utilidad_curva_decision.png'}")


def conclusion(resumen, n_sin_vc_a, sin_vc):
    rb6, t6, _ = resumen["a6"]
    rb12, t12, _ = resumen["a12"]
    rbb, tb, _ = resumen["b6"]

    def fila(t, nombre):
        return t[t.estrategia.str.startswith(nombre)].iloc[0]

    m12 = fila(t12, "Modelo, umbral 30")
    r12 = fila(t12, "Regla")
    m6 = fila(t6, "Modelo, umbral 20")
    r6 = fila(t6, "Regla")
    rng = lambda rb: f"entre el {rb[0]} % y el {rb[1]} %" if rb else "en ningún umbral fiable"
    return f"""## Conclusión (en lenguaje sencillo)

- **¿Sirve el modelo para decidir?** Sí, dentro de un rango de umbrales razonable. Para plantear
  la gastrostomía pensando en los próximos 12 meses, usar el modelo es mejor que planteársela a
  todos, a nadie o usar la regla simple (bulbar <= 6 o capacidad vital < 50 %) {rng(rb12)}
  de riesgo; a 6 meses, {rng(rb6)}.
- **En números, a 12 meses y con un umbral del 30 %:** de cada 100 pacientes se le plantearía a
  unos {m12.planteados:.0f}; de ellos, unos {m12.con_evento:.0f} tendrán afectación respiratoria antes
  o a la vez que la nutricional (para ellos plantear pronto la gastrostomía es lo indicado) y se
  escaparían unos {m12.escapan:.0f} casos. La regla simple se lo plantearía a {r12.planteados:.0f}
  y acertaría en {r12.con_evento:.0f}, dejando escapar {r12.escapan:.0f}: la regla mira sobre
  todo la deglución y la capacidad vital de hoy, y no detecta a quien tiene la función bulbar
  conservada pero va camino de la VNI, que es justo el grupo en el que conviene adelantar la
  gastrostomía.
- **A 6 meses** (umbral 20 %): el modelo se lo plantearía a {m6.planteados:.0f} de cada 100
  (aciertos: {m6.con_evento:.0f}; casos escapados: {m6.escapan:.0f}); la regla, a {r6.planteados:.0f}
  (aciertos: {r6.con_evento:.0f}; escapados: {r6.escapan:.0f}). Para derivar a valoración
  respiratoria la curva es la misma (misma probabilidad) y el modelo es mejor que la regla
  "capacidad vital < 50 %" {rng(rbb)}.
- **Capacidad vital ausente:** {int(sin_vc.sum()):,} pacientes ({100 * sin_vc.mean():.0f} %) no la
  tienen en la primera visita. Excluirlos cambia poco las tablas (ver arriba), así que las
  conclusiones no dependen de cómo se trate ese hueco en la regla.
- **Límites:** son decisiones sobre tratamientos *recibidos* en ensayos clínicos (PRO-ACT), no sobre
  la necesidad clínica; el umbral lo debe elegir el equipo con el paciente según cuánto pese
  intervenir pronto frente a intervenir sin necesidad. A 6 meses, por encima del ~30 % el modelo
  apenas aporta (se le plantearía a muy pocos pacientes); a 12 meses el rango útil es más amplio
  porque los eventos son más frecuentes.
"""


def aviso():
    return """## Aviso para la app (requisito)
Si falta el ΔFS (normalmente porque no hay fecha de inicio de síntomas), la app debe avisar de que
la predicción respiratoria (solo VNI, ambos, respiración antes o a la vez) es menos fiable: en ese
subgrupo el AUC de VNI a 12 meses es 0,56, frente a ~0,70 en el resto (`results/robustez.md`,
sección C). El aviso está también en `results/modelo_coeficientes.json` (campo `avisos`).
"""


if __name__ == "__main__":
    main()

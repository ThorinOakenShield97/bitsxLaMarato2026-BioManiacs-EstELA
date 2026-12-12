#!/usr/bin/env python3
"""
09_voz_degradacion.py
¿Cuánto se pierde si la subescala bulbar del landmark se estima con la voz en vez de con el
ALSFRS-R? Modelo landmark principal (03), mismos folds, landmark = primera visita.

En cada fold el modelo se entrena con la bulbar real; en test se sustituye la bulbar del landmark
por bulbar + residuo del modelo de voz (08, residuos de CV por persona y repetición), recortado a
0-12, con 20 repeticiones. Escenarios:
  - voz_{a,b,c}_tramo: residuo del conjunto de variables a/b/c (08), muestreado del tramo de
    bulbar real correspondiente (12, 9-11, <= 8). El del mejor conjunto es el principal.
  - voz_a_todos: comparación con todos los residuos del conjunto (a) juntos.
La pendiente bulbar previa y el ΔFS se mantienen reales.
Métricas a 6 y 12 meses para solo gastrostomía y "respiración antes o a la vez": AUC y
calibración (predicho/observado con Aalen-Johansen, error por deciles), media e intervalo
(percentiles 2,5-97,5) entre repeticiones.

Salidas: results/voz.md (incluye 07 y 08), results/voz_degradacion.png,
         results/voz_degradacion.json (tabla agregada)
"""
import importlib.util
import json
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
N_REP = 20
CAUSAS_EVAL = ["solo_gastrostomia", "respiracion_antes_o_a_la_vez"]
TRAMOS = [("<= 8", -np.inf, 8.5), ("9-11", 8.5, 11.5), ("12", 11.5, np.inf)]
CITA = ("Dubbioso R, Spisto M, Verde L, Iuzzolino VV, Senerchia G, Salvatore E, et al., Sannino G. "
        "Voice signals database of ALS patients with different dysarthria severity and healthy "
        "controls. *Scientific Data*. 2024;11:800.")

_spec = importlib.util.spec_from_file_location("modelo_landmark", RAIZ / "src/03_modelo_landmark.py")
lm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lm)


def tramo_de(b):
    out = np.empty(len(b), dtype=object)
    for nombre, lo, hi in TRAMOS:
        out[(b > lo) & (b <= hi)] = nombre
    return out


def resumen(vals):
    v = np.asarray(vals, float)
    return v.mean(), np.percentile(v, 2.5), np.percentile(v, 97.5)


def main():
    t0 = time.time()
    forma = json.load(open(RES / "modelo_coeficientes.json", encoding="utf-8"))["forma_horizonte"]
    mv = json.load(open(RES / "voz_metricas_modelo.json", encoding="utf-8"))
    conjuntos = list(mv["conjuntos"])
    filas = pd.read_parquet(PROC / "landmarks.parquet")
    L = (filas.drop_duplicates("landmark_id").sort_values("landmark_id")
               .reset_index(drop=True).drop(columns=["s", "y"]))
    ids = np.sort(L.subject_id.unique())
    perm = np.random.default_rng(lm.SEMILLA).permutation(ids)
    fold_de = pd.Series(np.arange(len(perm)) % lm.N_FOLDS, index=perm)
    L["fold"] = L.subject_id.map(fold_de).to_numpy()
    filas["fold"] = filas.subject_id.map(fold_de).to_numpy()
    Lp = L[(L.primera_visita == 1).to_numpy()].reset_index(drop=True)
    tr_p = tramo_de(Lp.bulbar.to_numpy())

    rv = pd.read_parquet(PROC / "voz_residuos_cv.parquet")
    por_tramo = {c: {t: rv.residuo[(rv.conjunto == c) & (rv.tramo == t)].to_numpy()
                     for t, _, _ in TRAMOS} for c in conjuntos}
    todos_a = rv.residuo[rv.conjunto == "a"].to_numpy()

    escenarios = ["real"] + [f"voz_{c}_tramo" for c in conjuntos] + ["voz_a_todos"]
    cif = {k: np.zeros((1 if k == "real" else N_REP, len(Lp), lm.HMAX, 5)) for k in escenarios}
    rng = np.random.default_rng(lm.SEMILLA)
    for f in range(lm.N_FOLDS):
        par = lm.aprender(L[L.fold != f], forma)
        res, _ = lm.ajustar(filas[filas.fold != f], par)
        te = (Lp.fold == f).to_numpy()
        Lte = Lp[te].copy()
        b = Lte.bulbar.to_numpy()
        cif["real"][0, te] = lm.predecir_cif(res, par, Lte)
        for r in range(N_REP):
            ruidos = {f"voz_{c}_tramo": np.array([rng.choice(por_tramo[c][t]) if t is not None else 0.0
                                                  for t in tr_p[te]]) for c in conjuntos}
            ruidos["voz_a_todos"] = rng.choice(todos_a, size=len(b))
            for k, ruido in ruidos.items():
                Lv = Lte.copy()
                Lv["bulbar"] = np.clip(b + ruido, 0, 12)   # NaN se mantiene NaN (imputación)
                cif[k][r, te] = lm.predecir_cif(res, par, Lv)
    # Comprobación: con la bulbar real se reproducen las predicciones fuera de fold de 03
    pred03 = pd.read_parquet(PROC / "predicciones_cv.parquet").set_index("landmark_id")
    dif = np.abs(cif["real"][0, :, 11, 1] -
                 pred03.loc[Lp.landmark_id, "cif_solo_gastrostomia_12m"].to_numpy()).max()
    assert dif < 1e-8, f"no se reproduce 03 (dif {dif})"

    filas_m = []
    for k in escenarios:
        for r in range(cif[k].shape[0]):
            met, _ = lm.evaluar(Lp, cif[k][r])
            filas_m.append(met[met.causa.isin(CAUSAS_EVAL)].assign(escenario=k, rep=r))
    M = pd.concat(filas_m)
    agg = (M.groupby(["escenario", "H", "causa"])
             .agg(AUC=("AUC", resumen), pred=("pred", resumen), obs=("obs", "mean"),
                  ici=("ici", resumen)).reset_index())
    grafico(agg, mv, RES / "voz_degradacion.png")
    # Tabla agregada en JSON (la usa export_web.py; nunca datos por persona)
    json.dump({"n_repeticiones": N_REP, "mejor_conjunto": mv["mejor_conjunto"],
               "landmark": "primera visita", "pacientes_proact": int(len(Lp)),
               "filas": [{"escenario": r.escenario, "H": int(r.H), "causa": r.causa,
                          "AUC": r.AUC[0], "AUC_intervalo": [r.AUC[1], r.AUC[2]],
                          "predicho": r.pred[0], "observado": r.obs, "error_calibracion": r.ici[0]}
                         for r in agg.itertuples()]},
              open(RES / "voz_degradacion.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    escribir(agg, mv, len(Lp), time.time() - t0)
    print(agg.assign(AUC=agg.AUC.map(lambda x: f"{x[0]:.3f} [{x[1]:.3f}-{x[2]:.3f}]"),
                     pred=agg.pred.map(lambda x: f"{100 * x[0]:.1f} %"),
                     obs=agg.obs.map(lambda x: f"{100 * x:.1f} %"),
                     ici=agg.ici.map(lambda x: f"{100 * x[0]:.1f} pp")).to_string(index=False))
    print(f"\nGuardado: results/voz.md, results/voz_degradacion.png ({time.time() - t0:.0f} s)")


def etiquetas(mv):
    e = {"real": "Bulbar real (ALSFRS-R)", "voz_a_todos": "Voz (a), todos los residuos"}
    for c, d in mv["conjuntos"].items():
        e[f"voz_{c}_tramo"] = f"Voz ({c}) {d['descripcion']}, por tramo"
    return e


def grafico(agg, mv, ruta):
    orden = ["real"] + [f"voz_{c}_tramo" for c in mv["conjuntos"]] + ["voz_a_todos"]
    colores = ["#2b6cb0", "#c53030", "#805ad5", "#38a169", "#d69e2e"]
    et = etiquetas(mv)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
    for ax, causa in zip(axes, CAUSAS_EVAL):
        for i, esc in enumerate(orden):
            for j, H in enumerate(lm.HORIZONTES_EVAL):
                r = agg[(agg.escenario == esc) & (agg.causa == causa) & (agg.H == H)].iloc[0]
                x = j + (i - (len(orden) - 1) / 2) * 0.13
                m, lo, hi = r.AUC
                ax.errorbar(x, m, yerr=[[m - lo], [hi - m]], fmt="o", color=colores[i], capsize=3,
                            label=et[esc] if j == 0 else None)
        ax.set_xticks(range(len(lm.HORIZONTES_EVAL)), [f"{h} meses" for h in lm.HORIZONTES_EVAL])
        ax.set_title(causa.replace("_", " "))
        ax.set_ylabel("AUC (media e intervalo en 20 repeticiones)")
        ax.grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=7, loc="lower left")
    fig.suptitle("Pérdida de discriminación al estimar la bulbar con la voz · landmark = primera visita")
    fig.tight_layout()
    fig.savefig(ruta, dpi=120)
    plt.close(fig)


def escribir(agg, mv, n_pac, segundos):
    conc = pd.read_csv(RES / "voz_concordancia.csv")
    feat = pd.read_parquet(PROC / "voz_features.parquet")
    vel = feat.groupby("Category")[["rate_PA", "rate_TA", "rate_KA"]].median()
    met = mv["metricas"]
    mejor = mv["mejor_conjunto"]
    Rm = met[f"ridge_{mejor}"]
    Ra = met["ridge_a"]
    s6 = Rm["bulbar_le6"]
    desc = {c: d["descripcion"] for c, d in mv["conjuntos"].items()}
    et = etiquetas(mv)

    def ic(x):
        return f"{x[0]:.2f} [{x[1]:.2f}–{x[2]:.2f}]"

    def f(esc, H, causa):
        return agg[(agg.escenario == esc) & (agg.H == H) & (agg.causa == causa)].iloc[0]

    def fila_modelo(nombre, r):
        rho = ("no aplica" if r["spearman"] is None else
               f"{r['spearman']:.2f} [{r['spearman_IC'][0]:.2f}–{r['spearman_IC'][1]:.2f}]")
        return (f"| {nombre} | {r['MAE']:.2f} [{r['MAE_IC'][0]:.2f}–{r['MAE_IC'][1]:.2f}] | {rho} | "
                f"{ic(r['bulbar_le6']['sensibilidad'])} | {ic(r['bulbar_le6']['especificidad'])} |")

    # Tabla de degradación detallada: real, mejor (por tramo), (a) por tramo si distinto, (a) todos
    cols = ["real", f"voz_{mejor}_tramo"] + (["voz_a_tramo"] if mejor != "a" else []) + ["voz_a_todos"]
    filas_deg = []
    for H in lm.HORIZONTES_EVAL:
        for causa in CAUSAS_EVAL:
            r0 = f("real", H, causa)
            celdas = []
            for esc in cols:
                r = f(esc, H, causa)
                auc = (f"{r.AUC[0]:.3f}" if esc == "real" else
                       f"{r.AUC[0]:.3f} [{r.AUC[1]:.3f}–{r.AUC[2]:.3f}] ({r.AUC[0] - r0.AUC[0]:+.3f})")
                celdas.append(f"{auc} · {100 * r.pred[0]:.1f} % / {100 * r.obs:.1f} % · "
                              f"{100 * r.ici[0]:.1f} pp")
            filas_deg.append(f"| {H} m | {causa.replace('_', ' ')} | " + " | ".join(celdas) + " |")

    # Tabla comparativa de conjuntos
    g_real = f("real", 12, "solo_gastrostomia").AUC[0]
    comp = []
    for c in mv["conjuntos"]:
        r = met[f"ridge_{c}"]
        g = f(f"voz_{c}_tramo", 12, "solo_gastrostomia")
        rr = f(f"voz_{c}_tramo", 12, "respiracion_antes_o_a_la_vez")
        comp.append(f"| ({c}) {desc[c]}{' **(mejor)**' if c == mejor else ''} | "
                    f"{mv['conjuntos'][c]['n_variables']} | {r['MAE']:.2f} [{r['MAE_IC'][0]:.2f}–"
                    f"{r['MAE_IC'][1]:.2f}] | {r['spearman']:.2f} | "
                    f"{r['bulbar_le6']['sensibilidad'][0]:.0%} (con predicción <= 6: "
                    f"{r['bulbar_le6']['n_predichos']}) | {g.AUC[0]:.3f} [{g.AUC[1]:.3f}–{g.AUC[2]:.3f}] | "
                    f"{rr.AUC[0]:.3f} |")

    gm = f(f"voz_{mejor}_tramo", 12, "solo_gastrostomia")
    ga = f("voz_a_tramo", 12, "solo_gastrostomia")
    rm = f(f"voz_{mejor}_tramo", 12, "respiracion_antes_o_a_la_vez")
    r_real = f("real", 12, "respiracion_antes_o_a_la_vez").AUC[0]
    ganancia = gm.AUC[0] - ga.AUC[0]
    coef = mv["coeficientes_finales"][mejor]

    txt = f"""# Voz (VOC-ALS) como sustituto de la subescala bulbar

Generado por `src/07_voz_features.py`, `src/08_voz_modelo.py` y `src/09_voz_degradacion.py`.

**Datos:** VOC-ALS. {CITA} Cita obligatoria según las condiciones de uso del dataset.

**Condiciones de uso:** solo investigación no comercial. No se pueden redistribuir los audios,
los metadatos por participante ni copias procesadas. Por eso las características y los residuos
por persona, y el modelo exportado (`data/processed/modelo_voz.json`), están solo en
`data/processed/` (fuera de git). En `results/` solo hay estadísticos agregados. El modelo de voz
**no se publicará** en la app hasta confirmar con IDIBELL que las condiciones lo permiten.

## 1. Datos y características (`07_voz_features.py`)
- {len(feat)} personas con una única sesión cada una: {(feat.Category == 'ALS').sum()} con ELA y
  {(feat.Category == 'HC').sum()} controles sanos (Nápoles, Italia). Grabación con móvil (Samsung
  Galaxy S8+, a unos 20 cm) a **8 kHz**, 16 bits.
- **Vocales y sílabas (con audio):** con Praat (parselmouth; tono de 75 a 500 Hz) se calculan
  F0 media y desviación, jitter local, shimmer local y HNR por tarea. **Coinciden con las que trae
  VOC-ALS:** Spearman entre {conc.spearman.min():.3f} y {conc.spearman.max():.3f}, y diferencia
  relativa mediana {conc.dif_relativa_mediana.max():.3g} en las 40 combinaciones de tarea y
  característica (`results/voz_concordancia.csv`).
- **Velocidad de sílabas** (/pa/ /ta/ /ka/): se cuentan los tramos sonoros. Es estable con
  distintos parámetros; con los picos de intensidad el mismo audio daba entre 1,7 y 6,6 sílabas/s
  según el ajuste. Medianas: ELA {vel.loc['ALS'].mean():.2f} sílabas/s, controles
  {vel.loc['HC'].mean():.2f}. Son más bajas que las habituales en diadococinesia (5-7/s), quizá por
  el protocolo de grabación. No hay anotaciones para validarlas, así que deben tomarse como
  aproximadas.
- **Habla conectada (sin audio):** monólogo, lectura y días de la semana solo aparecen como
  características precalculadas en el Excel (F0 media y desviación, HNR, jitter, shimmer). Están
  completas en los {mv['n_habla_conectada_completa']} de {mv['n_pacientes']} pacientes con ELA. No
  se pueden recalcular ni verificar (no hay audio), pero las de las vocales coinciden exactamente,
  así que es razonable suponer la misma receta.

## 2. Modelo voz → bulbar (`08_voz_modelo.py`)
{mv['n_pacientes']} pacientes con ELA; bulbar = habla + salivación + deglución (0-12).
Validación cruzada de {mv['cv']}. Imputación, estandarización y alfa del ridge se ajustan dentro
de cada fold. Tres conjuntos de variables, definidos antes de ver los resultados (máximo 18):
- **(a) {desc['a']}** ({mv['conjuntos']['a']['n_variables']} variables): F0 media y desviación,
  HNR, log jitter y log shimmer de /a/; velocidad de /pa/, /ta/ y /ka/; sexo.
- **(b) {desc['b']}** ({mv['conjuntos']['b']['n_variables']} variables): las 5 características de
  cada una de las 3 tareas; sexo.
- **(c) {desc['c']}** ({mv['conjuntos']['c']['n_variables']} variables): (a) + desviación de F0,
  HNR y log shimmer de cada tarea conectada.

Mejor conjunto = menor MAE ({mv['criterio']}): **({mejor})**. Ojo: elegir el mejor de tres con la
misma CV es ligeramente optimista.

| Modelo | MAE [IC 95 %] | Spearman [IC 95 %] | Bulbar <= 6: sensibilidad | Bulbar <= 6: especificidad |
|---|---|---|---|---|
{fila_modelo("Ridge (a) " + desc['a'], met['ridge_a'])}
{fila_modelo("Ridge (b) " + desc['b'], met['ridge_b'])}
{fila_modelo("Ridge (c) " + desc['c'], met['ridge_c'])}
{fila_modelo("Random forest (a) (comparación)", met['random_forest_a'])}
{fila_modelo("Predecir siempre la media de train", met['media_train'])}

Error por tramo de bulbar real, ridge ({mejor}) (sesgo = predicho − real):

| Tramo | Pacientes | MAE | Sesgo medio | DE del residuo (por repetición) |
|---|---|---|---|---|
""" + "\n".join(f"| {t} | {v['n']} | {v['MAE']:.2f} | {v['sesgo_medio']:+.2f} | "
                f"{mv['residuos_por_tramo'][mejor][t]['sd']:.2f} |"
                for t, v in Rm["por_tramo"].items()) + f"""

Coeficientes estandarizados del ridge ({mejor}) con todos los pacientes (alfa = {coef['alfa']:.0f}):
""" + ", ".join(f"{k} {v:+.2f}" for k, v in coef["coef"].items()) + f""".

**El modelo apenas ha visto el rango en el que se decide la gastrostomía.** Solo
{s6['n_reales']} de los {mv['n_pacientes']} pacientes tienen bulbar <= 6, y 41 tienen el máximo
(12). Ningún conjunto de variables reconoce a esos pacientes: con el mejor, sensibilidad
{s6['sensibilidad'][0]:.0%} (IC 95 % {s6['sensibilidad'][1]:.0%}–{s6['sensibilidad'][2]:.0%}).
Las predicciones se comprimen hacia la media: sobreestima unos
{Rm['por_tramo']['<= 8']['sesgo_medio']:.0f} puntos a los pacientes con bulbar <= 8 y subestima
unos {-Rm['por_tramo']['12']['sesgo_medio']:.1f} a los que tienen 12. Gráfico agregado, un panel
por conjunto: `results/voz_real_vs_predicho.png`.

## 3. Degradación del modelo landmark (`09_voz_degradacion.py`)
Modelo landmark principal, mismos 5 folds que `03`, landmark = primera visita ({n_pac:,}
pacientes de PRO-ACT). En test, la bulbar del landmark se sustituye por bulbar real + un residuo
del modelo de voz (recortado a 0-12), con {N_REP} repeticiones. Análisis principal: residuo del
tramo de bulbar real correspondiente (12, 9-11, <= 8), con el mejor conjunto ({mejor}).
Comparaciones: conjunto (a) por tramo y conjunto (a) con todos los residuos juntos.

La pendiente bulbar previa y el ΔFS se mantienen reales. Con la bulbar real se reproducen
exactamente las predicciones de `03` (comprobado). Cada celda: AUC [intervalo 2,5-97,5 % entre
repeticiones] (cambio frente a real) · predicho / observado (Aalen-Johansen) · error de
calibración por deciles.

| Horizonte | Causa | """ + " | ".join(et[c] for c in cols) + """ |
|---|---|""" + "---|" * len(cols) + "\n" + "\n".join(filas_deg) + f"""

Gráfico: `results/voz_degradacion.png`.

## 4. Comparación de los tres conjuntos de variables
Gastrostomía y respiración a 12 meses con la bulbar estimada por la voz (residuos por tramo).
Con la bulbar real del ALSFRS-R: AUC de solo gastrostomía **{g_real:.3f}**; de respiración antes o
a la vez **{r_real:.3f}**.

| Conjunto | Variables | MAE [IC 95 %] | Spearman | Sensibilidad bulbar <= 6 | AUC solo gastrostomía, 12 m [intervalo] | AUC respiración antes o a la vez, 12 m |
|---|---|---|---|---|---|---|
""" + "\n".join(comp) + f"""

## Conclusión (en lenguaje sencillo)
- **¿Ayuda el habla conectada?** Poco. Añadir el monólogo, la lectura y los días de la semana a
  las vocales y sílabas mejora algo el orden de los pacientes (Spearman {Ra['spearman']:.2f} →
  {Rm['spearman']:.2f}), pero apenas el error (MAE {Ra['MAE']:.2f} → {Rm['MAE']:.2f}; los
  intervalos se solapan casi del todo). Con la bulbar estimada por el mejor modelo de voz, el AUC
  de gastrostomía a 12 meses es {gm.AUC[0]:.2f}, frente a {ga.AUC[0]:.2f} solo con vocales y
  sílabas ({ganancia:+.2f}) y {g_real:.2f} con la bulbar real.
- **¿Cuánto se pierde?** Si en lugar de las tres preguntas bulbares del ALSFRS-R se usa la voz, el
  modelo distingue {"bastante" if g_real - gm.AUC[0] >= 0.10 else "algo"} peor quién recibirá la
  gastrostomía en 12 meses ({g_real:.2f} → {gm.AUC[0]:.2f}). La calibración apenas cambia
  ({100 * gm.pred[0]:.1f} % predicho frente a {100 * gm.obs:.1f} % observado): el modelo sigue
  acertando la cifra media, pero ordena peor a los pacientes. Para "respiración antes o a la vez"
  casi no cambia ({r_real:.2f} → {rm.AUC[0]:.2f}), porque esa predicción depende menos de la bulbar.
- **Por qué:** con los datos de VOC-ALS, la voz acierta razonablemente con afectación leve
  (bulbar 9-11: error medio {Rm['por_tramo']['9-11']['MAE']:.1f} puntos), pero tira todas las
  predicciones hacia el centro y no reconoce a los pacientes con la bulbar muy afectada
  (bulbar <= 6), que es justo donde se decide la gastrostomía. Con solo {s6['n_reales']} pacientes
  así ningún conjunto de variables lo aprende: el límite parece estar más en la muestra que en
  las variables.
- **¿Para qué sirve hoy?** No sirve para sustituir al ALSFRS-R en consulta. Podría servir entre
  visitas como señal de alarma (si la voz empeora, adelantar la visita), pero eso aún no está
  demostrado: VOC-ALS tiene una sola grabación por persona. Para que sea útil para decidir, hacen
  falta más pacientes con afectación bulbar, grabaciones repetidas en el tiempo de la misma
  persona y mejor audio.

## Limitaciones
- **Muestra pequeña:** {mv['n_pacientes']} pacientes con ELA y solo {s6['n_reales']} con
  bulbar <= 6. Intervalos de confianza amplios; elegir el mejor de tres conjuntos con la misma CV
  es ligeramente optimista.
- **Población italiana** de un único centro (Nápoles); la voz depende del idioma (sobre todo el
  habla conectada). PRO-ACT es sobre todo norteamericano.
- **Un solo momento por persona:** no se puede saber si la voz sigue los cambios de la bulbar en
  la misma persona, que es lo que haría falta entre visitas.
- **Grabación con un móvil concreto** en condiciones controladas (silencio, distancia y ángulo
  fijos). En casa y con otros móviles el error será mayor.
- **Audio a 8 kHz:** solo se conservan frecuencias hasta 4 kHz, lo que limita las medidas de
  ruido y articulación (HNR, consonantes). La velocidad de sílabas no está validada con
  anotaciones. Las características de habla conectada no se pueden recalcular (no hay audio).
- **Sin validación externa** del modelo de voz.
- La degradación supone que el error de la voz en VOC-ALS se traslada tal cual a PRO-ACT. Además,
  no se actualizan con la voz el ΔFS ni la pendiente bulbar, así que la pérdida real podría ser
  mayor.

_Tiempo de `09_voz_degradacion.py`: {segundos:.0f} s._
"""
    (RES / "voz.md").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()

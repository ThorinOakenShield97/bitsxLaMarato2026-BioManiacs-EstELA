#!/usr/bin/env python3
"""
03_modelo_multinomial.py  (MODELO DE COMPARACIÓN: el principal es 03_modelo_landmark.py)
Riesgos competitivos en tiempo discreto: regresión logística multinomial sobre persona-mes.
Salida mensual: 0 sin evento, 1 solo gastrostomía, 2 solo VNI, 3 ambos, 4 muerte.

- Partición 80/20 por subject_id (semilla fija); medianas de imputación aprendidas en train.
- Variables en unidades clínicas (sin estandarizar); odds ratios por unidades clínicas.
- Predicción dinámica por landmark: covariables congeladas en la visita, mes avanzando.
- Evaluación en test a 6 y 12 meses: AUC por causa y calibración por deciles (Aalen-Johansen).

Entrada: data/processed/persona_mes.parquet, visitas.parquet, eventos.parquet
Salida:  results/odds_ratios_modelo_mensual.csv, results/metricas_modelo_mensual.md, results/modelo_coeficientes_mensual.json,
         results/calibracion_*.png, results/odds_ratios_modelo_mensual.png,
         data/processed/predicciones_test.parquet (intermedio, no se sube)
"""
import json
import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from lifelines import AalenJohansenFitter
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_DAVID_CLAUDE_OPUS/
PROC = RAIZ / "data/processed"
RES = RAIZ / "results"
DIAS_MES = 30.44
SEMILLA = 42
FRAC_TEST = 0.20
HORIZONTES_CIF = [3, 6, 12]
HORIZONTES_EVAL = [6, 12]

CATEGORIAS = {0: "sin_evento", 1: "solo_gastrostomia", 2: "solo_vni", 3: "ambos", 4: "muerte"}
# Causas evaluadas: nombre -> códigos de y que cuentan como caso
CAUSAS = {"solo_gastrostomia": [1], "solo_vni": [2], "ambos": [3], "muerte": [4],
          "respiracion_antes_o_a_la_vez": [2, 3]}

# Variables continuas: (unidad del OR en unidades de la variable, texto)
CONTINUAS = {
    "bulbar": (1, "por 1 punto más (0-12)"),
    "respiratoria": (1, "por 1 punto más (0-12)"),
    "vc": (10, "por 10 % más del previsto"),
    "peso_pct_cambio": (-5, "por 5 % de pérdida de peso"),
    "dfs": (0.5, "por 0,5 puntos/mes más"),
    "pend_bulbar": (1, "por 1 punto/mes más"),
    "pend_vc": (1, "por 1 %/mes más"),
    "edad": (10, "por 10 años más"),
}
CON_INDICADOR = ["vc", "peso_pct_cambio", "dfs", "pend_bulbar", "pend_vc", "edad"]
TRAMOS = [(3, 5, "mes_3_5"), (6, 8, "mes_6_8"), (9, 11, "mes_9_11"), (12, 10**6, "mes_12_mas")]
BINARIAS = {
    "sexo_mujer": "mujer vs hombre",
    "vc_SVC": "capacidad vital medida con SVC vs FVC",
    "inicio_bulbar": "inicio bulbar vs no bulbar",
    "inicio_desconocido": "inicio desconocido vs no bulbar",
    **{t[2]: f"meses {t[0]}-{t[1] if t[1] < 10**6 else '+'} desde la entrada vs 0-2"
       for t in TRAMOS},
    **{f"{c}_ausente": f"{c} ausente (imputado con la mediana)" for c in CON_INDICADOR},
}


# --------------------------------------------------------------------------- #
# Diseño de variables
# --------------------------------------------------------------------------- #
def aprender_parametros(df):
    return {"medianas": {c: float(df[c].median()) for c in CONTINUAS},
            "moda_sexo": float(df.sexo_mujer.mode().iloc[0])}


def tramos_mes(mes):
    mes = np.asarray(mes)
    return {nombre: ((mes >= a) & (mes <= b)).astype(float) for a, b, nombre in TRAMOS}


def disenar(df, par, mes=None, medias=None):
    """Matriz de diseño. `mes` sobrescribe el mes desde la entrada (predicción)."""
    X = pd.DataFrame(index=df.index)
    X["const"] = 1.0
    for c in CONTINUAS:
        if c in CON_INDICADOR:
            X[f"{c}_ausente"] = df[c].isna().astype(float)
        X[c] = df[c].fillna(par["medianas"][c]).astype(float)
        if medias is not None:
            X[c] -= medias[c]
    X["sexo_mujer"] = df.sexo_mujer.fillna(par["moda_sexo"]).astype(float)
    X["vc_SVC"] = (df.vc_tipo == "SVC").astype(float)
    X["inicio_bulbar"] = (df.inicio_bulbar == "bulbar").astype(float)
    X["inicio_desconocido"] = (df.inicio_bulbar == "desconocido").astype(float)
    for nombre, val in tramos_mes(df.mes_desde_entrada if mes is None else mes).items():
        X[nombre] = val
    return X


class ModeloSklearn:
    """Adaptador para devolver probabilidades en el orden fijo de las 5 categorías."""
    def __init__(self, modelo, clases):
        self.modelo = modelo
        self.clases = np.asarray(clases, dtype=int)

    def predict(self, X):
        p = self.modelo.predict_proba(X.drop(columns=["const"], errors="ignore"))
        salida = np.zeros((len(X), 5), dtype=float)
        salida[:, self.clases] = p
        return salida


# --------------------------------------------------------------------------- #
# Ajuste
# --------------------------------------------------------------------------- #
def ajustar(pm_tr, par):
    y = pm_tr.y.to_numpy()
    for medias, etiqueta in [(None, "MNLogit, unidades clínicas"),
                             ({c: float(pm_tr[c].fillna(par["medianas"][c]).mean())
                               for c in CONTINUAS}, "MNLogit, continuas centradas")]:
        X = disenar(pm_tr, par, medias=medias)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                res = sm.MNLogit(y, X).fit(method="newton", maxiter=200, disp=False)
            except Exception as e:     # p. ej. hessiana singular
                print(f"  {etiqueta}: error {e}")
                continue
        if res.mle_retvals.get("converged") and np.isfinite(res.bse.to_numpy()).all():
            print(f"  {etiqueta}: convergió en {res.mle_retvals.get('iterations')} iteraciones")
            return res, medias, etiqueta, list(X.columns)
        print(f"  {etiqueta}: NO convergió")
    # L2 estabiliza la estimación ante separación o colinealidad. Se mantiene la escala
    # clínica; el intercepto de sklearn sustituye la columna const de MNLogit.
    medias = {c: float(pm_tr[c].fillna(par["medianas"][c]).mean()) for c in CONTINUAS}
    X = disenar(pm_tr, par, medias=medias)
    # En sklearn 1.8+ `alpha` expresa directamente la fuerza L2 (equivale a 1/C).
    modelo = LogisticRegression(alpha=0.1, solver="lbfgs", max_iter=3000)
    modelo.fit(X.drop(columns=["const"]), y)
    print(f"  scikit-learn LogisticRegression L2 (alpha=0.1): convergió en "
          f"{modelo.n_iter_.max()} iteraciones")
    return ModeloSklearn(modelo, modelo.classes_), medias, "scikit-learn LogisticRegression L2 (alpha=0.1; C=10)", list(X.columns)


def tabla_or(res, columnas):
    filas = []
    if isinstance(res, ModeloSklearn):
        mdl = res.modelo
        clases = list(map(int, mdl.classes_))
        base = clases.index(0)
        vars_modelo = [c for c in columnas if c != "const"]
        for clase in [c for c in clases if c != 0]:
            j = clases.index(clase)
            cat = CATEGORIAS[clase]
            for var in columnas:
                if var == "const":
                    b = float(mdl.intercept_[j] - mdl.intercept_[base])
                else:
                    i = vars_modelo.index(var)
                    b = float(mdl.coef_[j, i] - mdl.coef_[base, i])
                u, texto = CONTINUAS[var] if var in CONTINUAS else (1, BINARIAS.get(var, ""))
                filas.append({"desenlace_vs_sin_evento": cat, "variable": var, "unidad": texto,
                              "OR": np.exp(b * u), "IC95_inf": np.nan, "IC95_sup": np.nan,
                              "p": np.nan, "coef": b, "ee": np.nan})
        return pd.DataFrame(filas)

    params, bse, pv = res.params, res.bse, res.pvalues
    for j in range(params.shape[1]):
        cat = CATEGORIAS[j + 1]
        for i, var in enumerate(columnas):
            if var == "const":
                continue
            u, texto = CONTINUAS[var] if var in CONTINUAS else (1, BINARIAS.get(var, ""))
            b, s = params.iloc[i, j], bse.iloc[i, j]
            lo, hi = sorted([np.exp((b - 1.96 * s) * u), np.exp((b + 1.96 * s) * u)])
            filas.append({"desenlace_vs_sin_evento": cat, "variable": var, "unidad": texto,
                          "OR": np.exp(b * u), "IC95_inf": lo, "IC95_sup": hi,
                          "p": pv.iloc[i, j], "coef": b, "ee": s})
    return pd.DataFrame(filas)


# --------------------------------------------------------------------------- #
# Predicción dinámica
# --------------------------------------------------------------------------- #
def predecir_cif(res, par, medias, columnas, L, hmax=12):
    """CIF acumulada por categoría a 1..hmax meses desde el mes k0 de cada landmark.
    Devuelve array (n, hmax, 5); [:, h-1, j] = P(primer evento j en los próximos h meses)."""
    n = len(L)
    cif = np.zeros((n, hmax, 5))
    S = np.ones(n)
    acum = np.zeros((n, 5))
    for s in range(hmax):
        X = disenar(L, par, mes=L.k0.to_numpy() + s, medias=medias)[columnas]
        p = np.asarray(res.predict(X))
        acum[:, 1:] += S[:, None] * p[:, 1:]
        S = S * p[:, 0]
        acum[:, 0] = S
        cif[:, s, :] = acum
    return cif


def landmarks(pm, vis, ev, ids):
    """Landmark 'primera' (visita basal, mes k_ini) y 'todas' (basal + visitas posteriores
    anteriores al primer evento). k0 = primer mes predicho."""
    info = ev.set_index("subject_id")
    base = pm[pm.subject_id.isin(ids)].sort_values(["subject_id", "k"]).drop_duplicates("subject_id")
    prim = base.rename(columns={"dia_visita_cov": "dia"}).copy()
    prim["k0"] = prim.k
    cols = ["subject_id", "dia", "k0"] + list(CONTINUAS) + ["sexo_mujer", "vc_tipo",
                                                           "inicio_bulbar"]
    prim = prim[cols]

    v = vis[vis.subject_id.isin(ids)].copy()
    v = v[v.dia > v.subject_id.map(prim.set_index("subject_id").dia)]
    v["k0"] = np.floor(v.dia / DIAS_MES).astype(int) + 1
    todas = pd.concat([prim, v[cols]], ignore_index=True)

    out = {}
    for nombre, L in [("primera", prim), ("todas", todas)]:
        L = L.copy()
        L["k_fin"] = L.subject_id.map(info.k_fin)
        L["cod"] = L.subject_id.map(info.primer_evento_cod)
        L = L[L.k_fin >= L.k0].reset_index(drop=True)   # en riesgo al inicio del mes k0
        L["mes_desde_entrada"] = L.k0
        out[nombre] = L
    return out


# --------------------------------------------------------------------------- #
# Evaluación
# --------------------------------------------------------------------------- #
def casos_controles(L, H, codigos):
    ultimo = L.k0 + H - 1
    ev_dentro = (L.cod > 0) & (L.k_fin <= ultimo)
    caso = ev_dentro & L.cod.isin(codigos)
    control = ~caso & (ev_dentro | (L.k_fin >= ultimo))
    return caso.to_numpy(), control.to_numpy()


def aj_cif(T, E, codigos, H):
    """Incidencia acumulada observada a H meses (Aalen-Johansen) para los códigos dados."""
    E2 = np.where(np.isin(E, codigos), 9, E)
    if (E2 == 9).sum() == 0:
        return 0.0
    aj = AalenJohansenFitter(calculate_variance=False, seed=SEMILLA)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        aj.fit(T, E2, event_of_interest=9)
    cd = aj.cumulative_density_.iloc[:, 0]
    cd = cd[cd.index <= H]
    return float(cd.iloc[-1]) if len(cd) else 0.0


def evaluar(L, cif):
    filas, calib = [], {}
    T = (L.k_fin - L.k0 + 1).to_numpy()   # meses observados desde k0 (incluido el del evento)
    E = L.cod.to_numpy()
    for H in HORIZONTES_EVAL:
        for causa, cods in CAUSAS.items():
            pred = cif[:, H - 1, cods].sum(axis=1)
            caso, ctrl = casos_controles(L, H, cods)
            m = caso | ctrl
            auc = roc_auc_score(caso[m], pred[m]) if caso[m].any() and (~caso[m]).any() else np.nan
            # Calibración por deciles
            dec = pd.qcut(pd.Series(pred).rank(method="first"), 10, labels=False)
            pts = []
            for d in range(10):
                idx = (dec == d).to_numpy()
                pts.append((pred[idx].mean(), aj_cif(T[idx], E[idx], cods, H), idx.sum()))
            pts = np.array(pts)
            obs_total = aj_cif(T, E, cods, H)
            ici = np.average(np.abs(pts[:, 0] - pts[:, 1]), weights=pts[:, 2])
            calib[(H, causa)] = pts
            filas.append({"horizonte_meses": H, "causa": causa, "AUC": auc,
                          "casos": int(caso.sum()), "controles": int(ctrl.sum()),
                          "excluidos_censura": int((~m).sum()),
                          "riesgo_medio_predicho": pred.mean(), "incidencia_AJ": obs_total,
                          "error_calibracion_deciles": ici})
    return pd.DataFrame(filas), calib


def grafico_calibracion(calib, titulo, ruta):
    causas = list(CAUSAS)
    fig, axes = plt.subplots(len(HORIZONTES_EVAL), len(causas), figsize=(4 * len(causas), 8))
    for i, H in enumerate(HORIZONTES_EVAL):
        for j, causa in enumerate(causas):
            ax = axes[i, j]
            pts = calib[(H, causa)]
            lim = max(pts[:, :2].max() * 1.1, 0.05)
            ax.plot([0, lim], [0, lim], color="#999999", lw=1, ls="--")
            ax.plot(pts[:, 0], pts[:, 1], "o-", color="#2b6cb0", ms=4)
            ax.set_xlim(0, lim); ax.set_ylim(0, lim)
            ax.set_title(f"{causa.replace('_', ' ')} · {H} m", fontsize=10)
            if i == len(HORIZONTES_EVAL) - 1:
                ax.set_xlabel("Riesgo predicho (media del decil)")
            if j == 0:
                ax.set_ylabel("Incidencia observada (Aalen-Johansen)")
    fig.suptitle(titulo)
    fig.tight_layout()
    fig.savefig(ruta, dpi=120)
    plt.close(fig)


def grafico_or(tor, ruta):
    tor = tor[~tor.variable.str.endswith("_ausente")]
    cats = tor.desenlace_vs_sin_evento.unique()
    vars_ = list(dict.fromkeys(tor.variable))
    fig, axes = plt.subplots(1, len(cats), figsize=(4.2 * len(cats), 0.38 * len(vars_) + 1.5),
                             sharey=True)
    for ax, cat in zip(axes, cats):
        t = tor[tor.desenlace_vs_sin_evento == cat].set_index("variable").loc[vars_]
        yv = np.arange(len(vars_))[::-1]
        ax.errorbar(t.OR, yv, xerr=[t.OR - t.IC95_inf, t.IC95_sup - t.OR], fmt="o",
                    color="#2b6cb0", ms=4, capsize=2)
        ax.axvline(1, color="#999999", lw=1, ls="--")
        ax.set_xscale("log")
        ax.set_title(cat.replace("_", " "))
        ax.set_yticks(yv, vars_)
        ax.set_xlabel("Odds ratio (IC 95 %)")
    fig.tight_layout()
    fig.savefig(ruta, dpi=120)
    plt.close(fig)


# --------------------------------------------------------------------------- #
def main():
    RES.mkdir(exist_ok=True)
    pm = pd.read_parquet(PROC / "persona_mes.parquet")
    vis = pd.read_parquet(PROC / "visitas.parquet")
    ev = pd.read_parquet(PROC / "eventos.parquet")
    ev = ev[ev.muestra_principal].copy()
    vis = vis[vis.muestra_principal].copy()
    ev["k_fin"] = np.floor(ev.dia_evento / DIAS_MES).astype(int)

    # Partición por paciente
    ids = np.sort(pm.subject_id.unique())
    rng = np.random.default_rng(SEMILLA)
    test_ids = set(rng.choice(ids, size=int(round(FRAC_TEST * len(ids))), replace=False))
    tr = pm[~pm.subject_id.isin(test_ids)]
    print(f"Train: {tr.subject_id.nunique():,} pacientes, {len(tr):,} filas | "
          f"Test: {len(test_ids):,} pacientes, {len(pm) - len(tr):,} filas")
    print("Eventos en train por categoría: " +
          ", ".join(f"{CATEGORIAS[c]} {n}" for c, n in tr.y.value_counts().sort_index().items()))

    par = aprender_parametros(tr)
    print("Ajuste:")
    res, medias, metodo, columnas = ajustar(tr, par)

    tor = tabla_or(res, columnas)
    tor.to_csv(RES / "odds_ratios_modelo_mensual.csv", index=False, float_format="%.4g")
    grafico_or(tor, RES / "odds_ratios_modelo_mensual.png")

    # Predicción dinámica y evaluación en test
    L = landmarks(pm, vis, ev, test_ids)
    resultados, preds = {}, []
    for nombre, Ln in L.items():
        cif = predecir_cif(res, par, medias, columnas, Ln)
        met, calib = evaluar(Ln, cif)
        resultados[nombre] = met
        grafico_calibracion(calib, f"Calibración en test · landmark = {nombre} visita"
                            f"{'' if nombre == 'primera' else 's (varias filas por paciente)'}",
                            RES / f"calibracion_modelo_mensual_test_{nombre}.png")
        p = Ln[["subject_id", "dia", "k0"]].copy()
        p["landmark"] = nombre
        for h in HORIZONTES_CIF:
            for c in range(1, 5):
                p[f"cif_{CATEGORIAS[c]}_{h}m"] = cif[:, h - 1, c]
            p[f"p_respiracion_antes_o_a_la_vez_{h}m"] = cif[:, h - 1, [2, 3]].sum(axis=1)
        preds.append(p)
        print(f"\nLandmark = {nombre}: {len(Ln):,} landmarks de {Ln.subject_id.nunique():,} "
              f"pacientes de test")
        print(met[["horizonte_meses", "causa", "AUC", "casos", "controles",
                   "riesgo_medio_predicho", "incidencia_AJ", "error_calibracion_deciles"]]
              .to_string(index=False, float_format=lambda x: f"{x:.3f}"))

    altos = pd.concat([m.assign(landmark=n) for n, m in resultados.items()])
    altos = altos[altos.AUC > 0.95]
    if len(altos):
        print("\n¡AUC > 0,95! Posible fuga de información; se detiene sin guardar métricas:")
        print(altos[["landmark", "horizonte_meses", "causa", "AUC"]].to_string(index=False))
        sys.exit(1)

    pd.concat(preds).to_parquet(PROC / "predicciones_test.parquet", index=False)

    # JSON para la app (solo parámetros del modelo, ningún dato de paciente)
    if isinstance(res, ModeloSklearn):
        mdl = res.modelo
        vars_modelo = [c for c in columnas if c != "const"]
        coef = {}
        for j, clase in enumerate(map(int, mdl.classes_)):
            coef[CATEGORIAS[clase]] = {"const": float(mdl.intercept_[j]), **{
                v: float(mdl.coef_[j, i]) for i, v in enumerate(vars_modelo)}}
    else:
        coef = {"sin_evento": {v: 0.0 for v in columnas}}
        coef.update({CATEGORIAS[j + 1]: {v: float(res.params.iloc[i, j])
                                         for i, v in enumerate(columnas)}
                     for j in range(res.params.shape[1])})
    json.dump({
        "modelo": "Regresión logística multinomial en tiempo discreto (persona-mes)",
        "metodo_ajuste": metodo, "dias_por_mes": DIAS_MES,
        "categorias": {str(k): v for k, v in CATEGORIAS.items()}, "referencia": "sin_evento",
        "variables": columnas, "coeficientes": coef,
        "medianas_imputacion": par["medianas"], "moda_sexo_mujer": par["moda_sexo"],
        "medias_centrado": medias,
        "regularizacion": ("L2 alpha=0.1 (equivalente a C=10); IC y p no disponibles" if isinstance(res, ModeloSklearn)
                           else None),
        "indicadores_ausente": [f"{c}_ausente" for c in CON_INDICADOR],
        "tramos_mes_desde_entrada": {t[2]: [t[0], t[1] if t[1] < 10**6 else None] for t in TRAMOS},
        "categoria_referencia_tramo": "mes_0_2",
        "codificacion": {"vc_SVC": "1 si vc_tipo == 'SVC'",
                         "inicio_bulbar": "1 si inicio_bulbar == 'bulbar'",
                         "inicio_desconocido": "1 si inicio_bulbar == 'desconocido'",
                         "sexo_mujer": "1 mujer, 0 hombre"},
        "prediccion": "CIF_j(h) = sum_{s<h} S(s-1)·p_j(s); S(s) = prod p_0; covariables "
                      "congeladas en la visita y mes desde la entrada avanzando",
    }, open(RES / "modelo_coeficientes_mensual.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    escribir_metricas(resultados, tor, metodo, tr, test_ids, pm)
    print(f"\nGuardado en {RES}: odds_ratios_modelo_mensual.csv, odds_ratios_modelo_mensual.png, metricas_modelo_mensual.md, "
          f"modelo_coeficientes_mensual.json, calibracion_modelo_mensual_test_primera.png, "
          f"calibracion_modelo_mensual_test_todas.png")


def escribir_metricas(resultados, tor, metodo, tr, test_ids, pm):
    def tabla(met):
        lin = ["| Horizonte | Causa | AUC | Casos | Controles | Excluidos (censura) | "
               "Riesgo medio predicho | Incidencia observada (AJ) | Error de calibración |",
               "|---|---|---|---|---|---|---|---|---|"]
        for r in met.itertuples():
            lin.append(f"| {r.horizonte_meses} m | {r.causa.replace('_', ' ')} | {r.AUC:.3f} | "
                       f"{r.casos} | {r.controles} | {r.excluidos_censura} | "
                       f"{100 * r.riesgo_medio_predicho:.1f} % | {100 * r.incidencia_AJ:.1f} % | "
                       f"{100 * r.error_calibracion_deciles:.1f} pp |")
        return "\n".join(lin)

    sig = tor[(tor.p < 0.05) & ~tor.variable.str.endswith("_ausente")]
    nota_ajuste = (
        "- MNLogit no convergió; se usó regresión logística multinomial L2 (alpha=0.1; C=10). "
        "La tabla OR contiene estimaciones puntuales; el ajuste regularizado no aporta IC ni valores p.\n\n"
        if metodo.startswith("scikit-learn") else ""
    )
    txt = f"""# Métricas del modelo multinomial (test)

Generado por `src/03_modelo_multinomial.py`.

- Modelo: {metodo}. Riesgos competitivos en tiempo discreto (persona-mes), categoría de
  referencia = sin evento. Odds ratios en `results/odds_ratios_modelo_mensual.csv` y `results/odds_ratios_modelo_mensual.png`.
- Partición por paciente 80/20 (semilla {SEMILLA}): train {tr.subject_id.nunique():,} pacientes
  ({len(tr):,} filas); test {len(test_ids):,} pacientes ({len(pm) - len(tr):,} filas).
- Predicción: covariables de la visita (landmark) congeladas; se encadenan las probabilidades
  mensuales avanzando el mes desde la entrada. "Respiración antes o a la vez" = solo VNI + ambos.
- AUC por causa: casos = primer evento de esa causa dentro del horizonte; controles = otro
  evento antes del horizonte o seguimiento sin evento hasta el horizonte; los censurados antes
  del horizonte se excluyen.
- Calibración: deciles del riesgo predicho frente a la incidencia acumulada observada con
  Aalen-Johansen (lifelines). "Error de calibración" = media ponderada de |predicho − observado|
  entre deciles, en puntos porcentuales.

## Resultado principal: landmark = primera visita
{tabla(resultados['primera'])}

Gráfico: `results/calibracion_modelo_mensual_test_primera.png`

## Complemento: landmark = todas las visitas (varias filas por paciente)
Cada paciente aporta una fila por visita anterior a su primer evento, así que las filas no son
independientes: los AUC y la calibración son descriptivos (sin intervalos de confianza).

{tabla(resultados['todas'])}

Gráfico: `results/calibracion_modelo_mensual_test_todas.png`

## Asociaciones con p < 0,05 (OR por unidad clínica; solo disponibles con MNLogit)
| Desenlace vs sin evento | Variable | Unidad | OR (IC 95 %) |
|---|---|---|---|
""" + "\n".join(f"| {r.desenlace_vs_sin_evento.replace('_', ' ')} | {r.variable} | {r.unidad} | "
                f"{r.OR:.2f} ({r.IC95_inf:.2f}–{r.IC95_sup:.2f}) |" for r in sig.itertuples()) + """

{nota_ajuste}## Limitaciones
- Covariables congeladas en el landmark: la predicción a 12 meses no usa información posterior.
- El mes de la censura se observa solo en parte y entra con y = 0.
- El evento se fecha en la visita en que se detecta: retraso mediano ~20 días respecto al
  registro de "Gastrostomy tube insertion" (docs/validacion_etiqueta_gastrostomia.md).
- Gastrostomía y VNI son tratamientos recibidos, no necesidad clínica.
"""
    txt = txt.replace("{nota_ajuste}", nota_ajuste)
    (RES / "metricas_modelo_mensual.md").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()

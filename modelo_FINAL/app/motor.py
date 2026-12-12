"""
motor.py — Cálculo del modelo landmark para la app (sin Streamlit; solo numpy).

Reproduce exactamente src/03_modelo_landmark.py a partir de results/modelo_coeficientes.json:
diseño (imputación con medianas de entrenamiento, indicadores de ausente, codificación de
categorías, horizonte s), probabilidades mensuales (softmax con "sin evento" como referencia) e
incidencias acumuladas. También deriva, a partir de varias visitas, las variables que en el
entrenamiento se calcularon en src/01_preparar_datos.py: meses desde el inicio, ΔFS, % de cambio
de peso, pendientes (ventana de 6 meses, >= 2 medidas y >= 30 días) y el último valor de capacidad
vital (<= 90 días) y peso (<= 60 días).

Solo lee el JSON de coeficientes (agregado). Nunca datos de pacientes.
"""
import json
import math
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RUTA_JSON = AQUI.parent / "results" / "modelo_coeficientes.json"

DIAS_MES = 30.44
HMAX = 12
VENTANA_PENDIENTE = 6 * DIAS_MES
SPAN_MIN_PENDIENTE = 30
VENTANA_VC = 90
VENTANA_PESO = 60
VENTANA_PEND_RESP = 3 * DIAS_MES   # modelo final: pendiente respiratoria de 3 meses
VENTANA_GRIP = 90                  # modelo final: fuerza de prensión, último valor <= 90 días
CATEGORIAS = ["sin_evento", "solo_gastrostomia", "solo_vni", "ambos", "muerte"]

NOMBRES = {  # nombres legibles para la app
    "bulbar": "Subescala bulbar", "respiratoria": "Subescala respiratoria",
    "vc": "Capacidad vital (%)", "peso_pct_cambio": "Cambio de peso (%)",
    "dfs": "Velocidad de progresión (ΔFS)", "pend_bulbar": "Pendiente bulbar",
    "pend_vc": "Pendiente de capacidad vital", "edad": "Edad",
    "meses_desde_inicio": "Meses desde el inicio de síntomas", "sexo_mujer": "Sexo (mujer)",
    "vc_SVC": "Capacidad vital medida con SVC", "inicio_bulbar": "Inicio bulbar",
    "inicio_desconocido": "Inicio desconocido",
    "R_1_Dyspnea": "Disnea (R1)", "R_2_Orthopnea": "Ortopnea (R2)",
    "ALSFRS_R_Total": "ALSFRS-R total", "pend_resp_3m": "Pendiente respiratoria (3 meses)",
    "grip_kg": "Fuerza de prensión (kg)", "inicio_bulbar_x_bulbar": "Inicio bulbar × bulbar",
}


def cargar_modelo(ruta=RUTA_JSON):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def _falta(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


# --------------------------------------------------------------------------- #
# Diseño y predicción (idéntico a 03_modelo_landmark.disenar / predecir_cif)
# --------------------------------------------------------------------------- #
def _horizonte(s, forma):
    s = float(s)
    if forma == "tramos":
        return {"s_3_6": float(3 <= s <= 6), "s_7_12": float(s >= 7)}
    return {"s": s, "s2": s * s}


def vector_diseno(x, modelo, s):
    """x: dict con bulbar, respiratoria, vc, vc_tipo, peso_pct_cambio, dfs, pend_bulbar, pend_vc,
    edad, meses_desde_inicio, sexo_mujer, inicio_bulbar ('bulbar'|'no_bulbar'|'desconocido')."""
    med = modelo["medianas_imputacion"]
    hor = _horizonte(s, modelo["forma_horizonte"])
    fila = []
    for v in modelo["variables"]:
        if v == "const":
            val = 1.0
        elif v.endswith("_ausente"):
            val = float(_falta(x.get(v[: -len("_ausente")])))
        elif v in med:
            val = med[v] if _falta(x.get(v)) else float(x[v])
        elif v == "sexo_mujer":
            val = modelo["moda_sexo_mujer"] if _falta(x.get(v)) else float(x[v])
        elif v == "vc_SVC":
            val = float(x.get("vc_tipo") == "SVC")
        elif v == "inicio_bulbar":
            val = float(x.get("inicio_bulbar") == "bulbar")
        elif v == "inicio_desconocido":
            val = float(x.get("inicio_bulbar") == "desconocido")
        elif v == "inicio_bulbar_x_bulbar":    # interacción con la bulbar ya imputada
            b = med["bulbar"] if _falta(x.get("bulbar")) else float(x["bulbar"])
            val = float(x.get("inicio_bulbar") == "bulbar") * b
        elif v in hor:
            val = hor[v]
        else:
            raise KeyError(f"variable desconocida en el JSON: {v}")
        fila.append(val)
    return np.array(fila)


def _beta(modelo):
    """Matriz (n_variables, 4) de coeficientes en el orden de modelo['variables']."""
    return np.array([[modelo["coeficientes"][c][v] for c in CATEGORIAS[1:]]
                     for v in modelo["variables"]])


def probabilidades_mes(x, modelo, s):
    eta = vector_diseno(x, modelo, s) @ _beta(modelo)
    e = np.exp(np.concatenate([[0.0], eta]))
    return e / e.sum()


def incidencia_acumulada(x, modelo, hmax=HMAX):
    """Array (hmax, 5): [h-1, j] = P(primer evento j en los próximos h meses); [:, 0] = S(h)."""
    out = np.zeros((hmax, 5))
    acum = np.zeros(5)
    S = 1.0
    for s in range(1, hmax + 1):
        p = probabilidades_mes(x, modelo, s)
        acum[1:] += S * p[1:]
        S *= p[0]
        acum[0] = S
        out[s - 1] = acum
    return out


def resumen_riesgos(cif):
    """Diccionario con CIF a 3, 6 y 12 meses y P(respiración antes o a la vez)."""
    r = {}
    for h in (3, 6, 12):
        r[h] = {c: float(cif[h - 1, j]) for j, c in enumerate(CATEGORIAS) if j > 0}
        r[h]["respiracion_antes_o_a_la_vez"] = float(cif[h - 1, 2] + cif[h - 1, 3])
        r[h]["sin_evento"] = float(cif[h - 1, 0])
    return r


def contribuciones(x, modelo, causa, s=6):
    """Contribución de cada variable al logit de `causa` (vs sin evento) frente a un paciente de
    referencia (medianas de entrenamiento, hombre/mujer según la moda, inicio no bulbar, FVC,
    sin datos ausentes). Es independiente de s salvo por el horizonte, que se excluye."""
    j = CATEGORIAS.index(causa) - 1
    beta = _beta(modelo)[:, j]
    ref = referencia(modelo)
    dx = vector_diseno(x, modelo, s) - vector_diseno(ref, modelo, s)
    out = {}
    for v, b, d in zip(modelo["variables"], beta, dx):
        if v == "const" or v in ("s", "s2", "s_3_6", "s_7_12") or d == 0:
            continue
        out[v] = float(b * d)
    return out


def referencia(modelo):
    med = modelo["medianas_imputacion"]
    return {**{k: v for k, v in med.items()}, "sexo_mujer": modelo["moda_sexo_mujer"],
            "vc_tipo": "FVC", "inicio_bulbar": "no_bulbar"}


# --------------------------------------------------------------------------- #
# Variables a partir de las visitas (como en 01_preparar_datos.py)
# --------------------------------------------------------------------------- #
def _pendiente(dias, valores, dia, ventana=VENTANA_PENDIENTE):
    """Pendiente MCO (unidades/mes) con las medidas en [dia - ventana, dia], >= 2 y >= 30 días."""
    pts = [(d, v) for d, v in zip(dias, valores)
           if not _falta(v) and dia - ventana <= d <= dia]
    if len(pts) < 2:
        return None
    pts.sort()
    if pts[-1][0] - pts[0][0] < SPAN_MIN_PENDIENTE:
        return None
    xs = np.array([p[0] for p in pts]) / DIAS_MES
    ys = np.array([p[1] for p in pts], float)
    xc = xs - xs.mean()
    return float((xc * (ys - ys.mean())).sum() / (xc * xc).sum())


def _ultimo(dias, valores, dia, ventana, extra=None):
    """Último valor no ausente con día en [dia - ventana, dia]; devuelve (valor, extra)."""
    mejor = None
    for k, (d, v) in enumerate(zip(dias, valores)):
        if not _falta(v) and dia - ventana <= d <= dia and (mejor is None or d >= dias[mejor]):
            mejor = k
    if mejor is None:
        return None, None
    return valores[mejor], (extra[mejor] if extra is not None else None)


def variables_por_visita(paciente):
    """paciente: dict con edad, sexo_mujer (0/1/None), inicio_bulbar, meses_inicio_primera (meses
    desde el inicio de síntomas en la primera visita, o None) y visitas: lista de dicts con
    mes (meses desde la primera visita), bulbar, respiratoria, total (ALSFRS-R 0-48 o None),
    vc, vc_tipo ('FVC'|'SVC'), peso (kg). Devuelve una lista de x (una por visita, ordenadas)."""
    vis = sorted(paciente["visitas"], key=lambda v: v["mes"])
    dias = [v["mes"] * DIAS_MES for v in vis]
    pesos = [v.get("peso") for v in vis]
    peso_base = next((p for p in pesos if not _falta(p)), None)
    xs = []
    for i, v in enumerate(vis):
        d = dias[i]
        m_ini = (None if _falta(paciente.get("meses_inicio_primera"))
                 else paciente["meses_inicio_primera"] + v["mes"])
        total = v.get("total")
        dfs = ((48 - total) / m_ini if (not _falta(total) and m_ini is not None and m_ini > 0)
               else None)
        vc, vc_tipo = _ultimo(dias, [w.get("vc") for w in vis], d, VENTANA_VC,
                              [w.get("vc_tipo") for w in vis])
        peso, _ = _ultimo(dias, pesos, d, VENTANA_PESO)
        grip, _ = _ultimo(dias, [w.get("grip") for w in vis], d, VENTANA_GRIP)
        xs.append({
            "mes": v["mes"], "bulbar": v.get("bulbar"), "respiratoria": v.get("respiratoria"),
            "vc": vc, "vc_tipo": vc_tipo if vc is not None else None,
            "peso_pct_cambio": ((peso / peso_base - 1) * 100
                                if peso is not None and peso_base else None),
            "dfs": dfs,
            "pend_bulbar": _pendiente(dias, [w.get("bulbar") for w in vis], d),
            "pend_vc": _pendiente(dias, [w.get("vc") for w in vis], d),
            "pend_resp_3m": _pendiente(dias, [w.get("respiratoria") for w in vis], d,
                                       VENTANA_PEND_RESP),
            "R_1_Dyspnea": v.get("r1", (v.get("items") or {}).get("q10")),
            "R_2_Orthopnea": v.get("r2", (v.get("items") or {}).get("q11")),
            "ALSFRS_R_Total": total, "grip_kg": grip,
            "edad": paciente.get("edad"), "meses_desde_inicio": m_ini,
            "sexo_mujer": paciente.get("sexo_mujer"),
            "inicio_bulbar": paciente.get("inicio_bulbar") or "desconocido",
        })
    return xs


# --------------------------------------------------------------------------- #
# Validación de entradas
# --------------------------------------------------------------------------- #
def subescalas_desde_items(items):
    """items: dict q1..q12 (0-4; q5 = cortar sin gastrostomía). Devuelve bulbar, respiratoria, total."""
    q = [items.get(f"q{i}") for i in range(1, 13)]
    if any(_falta(v) for v in q):
        return None, None, None
    return q[0] + q[1] + q[2], q[9] + q[10] + q[11], sum(q)


def no_aplica(visita):
    """Motivos por los que el modelo no aplica (el paciente ya ha tenido el evento)."""
    m = []
    if visita.get("gastrostomia"):
        m.append("ya tiene gastrostomía")
    if visita.get("vni"):
        m.append("ya usa ventilación no invasiva (VNI)")
    items = visita.get("items") or {}
    if not _falta(items.get("q3")) and items["q3"] <= 1:
        m.append("deglución (ítem 3) <= 1, que el modelo cuenta como gastrostomía")
    if not _falta(items.get("q12")) and items["q12"] <= 3:
        m.append("insuficiencia respiratoria (ítem 12) <= 3, que el modelo cuenta como VNI")
    return m


def fuera_de_rango(x, modelo):
    """Variables fuera de los percentiles 1-99 del entrenamiento."""
    out = []
    for v, r in modelo.get("rangos_entrenamiento", {}).items():
        val = x.get(v)
        if not _falta(val) and (val < r["p1"] or val > r["p99"]):
            out.append((v, float(val), r["p1"], r["p99"]))
    return out


def avisos_aplicables(x, modelo):
    """Avisos del campo 'avisos' del JSON que se cumplen para x."""
    out = []
    for a in modelo.get("avisos", []):
        if a["id"] == "sin_dfs" and _falta(x.get("dfs")):
            out.append(a)
    return out

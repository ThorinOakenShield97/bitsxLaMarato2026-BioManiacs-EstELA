"""
motor_web.py — Motor de REFERENCIA para el portal web (fase 0).

Reproduce las reglas del ENTRENAMIENTO (src/01_preparar_datos.py y src/03_modelo_landmark.py), que
mandan sobre app/motor.py (Streamlit, plan B) cuando discrepan. La parte de diseño y predicción
(vector de diseño, softmax, incidencias acumuladas) se importa de app/motor.py sin modificarlo
(comprobada frente a 03, < 1e-9). Lo que añade es la DERIVACIÓN completa de variables a partir de
registros crudos.

TODOS los umbrales, ventanas, rangos y conversiones están en el diccionario PARAMETROS, que
export_web.py copia tal cual a modelo_web.json -> "parametros". Las funciones no contienen ningún
número escrito a mano salvo 0 y 1 (lo comprueba export_web.py analizando este archivo).

Reglas (resumen; detalle en web/docs/MODEL_SPEC.md):
  - registros del mismo día: marcas de evento ANTES de promediar; ítems y totales promediados;
  - aplicabilidad absorbente: no aplica si esta visita o una anterior tiene Q3 <= 1, Q5b informado
    (o casilla de gastrostomía) o R3 <= 3 (o casilla de VNI);
  - ALSFRS-R total: media de los dados; si falta, suma de los 12 ítems (Q5 = Q5a o Q5b); fuera
    de 0-48 -> ausente;
  - capacidad vital: intentos fuera de 10-200 % descartados; máximo de intentos y por día y tipo;
    última FVC en [t0-90, t0] o, si no, última SVC;
  - peso: kg/lb (sin unidad -> unidad más frecuente del paciente, empate kg; si ninguna, kg), media
    diaria, saltos > ±30 % frente al último aceptado descartados, % frente al primer aceptado
    (negativo = pérdida), ventana [t0-60, t0];
  - inicio: día_inicio = -meses_inicio_primera · 30,44, plausible en [-3650, 0];
  - ΔFS = (48 - total) / meses desde el inicio, solo si meses > 0;
  - pendientes MCO (unidades/mes) en [t0 - 182,64, t0], >= 2 medidas y >= 30 días.
Tiempos en días desde la primera visita (día 0). Sin dependencias de Streamlit.
"""
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent   # carpeta modelo_FINAL/
sys.path.insert(0, str(RAIZ / "app"))
import motor  # noqa: E402  (app/motor.py, solo lectura)

# --------------------------------------------------------------------------- #
# Parámetros (única fuente de números del motor; se exportan a modelo_web.json)
# --------------------------------------------------------------------------- #
PARAMETROS = {
    "tiempo": {"dias_por_mes": 30.44, "horizonte_max_meses": 12, "dia_primera_visita": 0},
    "aplicabilidad": {
        "gastrostomia_q3_max": 1,            # Q3 <= 1 -> gastrostomía
        "gastrostomia_si_q5b_informado": True,
        "gastrostomia_si_casilla": True,
        "vni_r3_max": 3,                      # R3 (q12) <= 3 -> VNI
        "vni_si_casilla": True,
        "marcas_antes_de_promediar": True,
        "absorbente": True,
    },
    "alsfrs": {
        "items": ["q1", "q2", "q3", "q4", "q5a", "q5b", "q6", "q7", "q8", "q9", "q10", "q11", "q12"],
        "item_min": 0, "item_max": 4,
        "items_bulbar": ["q1", "q2", "q3"],
        "items_respiratoria": ["q10", "q11", "q12"],
        "items_total": ["q1", "q2", "q3", "q4", "q5", "q6", "q7", "q8", "q9", "q10", "q11", "q12"],
        "q5_orden": ["q5a", "q5b"],           # Q5 = Q5a o, si falta, Q5b
        "total_min": 0, "total_max": 48,
        "agregado_mismo_dia": "media",
    },
    "capacidad_vital": {
        "intento_min_pct": 10, "intento_max_pct": 200,
        "agregado_intentos": "max", "agregado_mismo_dia_y_tipo": "max",
        "ventana_dias": 90, "preferencia_tipo": ["FVC", "SVC"],
    },
    "peso": {
        "minimo_exclusivo": 0,                # se usan pesos > 0
        "unidades": {"kg": "kg", "kilograms": "kg", "lb": "lb", "lbs": "lb", "pounds": "lb"},
        "factor_a_kg": {"kg": 1.0, "lb": 0.45359237},
        "unidad_si_ninguna": "kg", "desempate_unidad": "kg",
        "agregado_mismo_dia": "media",
        "salto_max_relativo": 0.30,
        "ventana_dias": 60,
        "factor_porcentaje": 100,
    },
    "inicio_sintomas": {"dia_inicio_min": -3650, "dia_inicio_max": 0},
    "dfs": {"puntuacion_max": 48, "meses_min_exclusivo": 0},
    "pendientes": {"ventana_meses": 6, "ventana_dias": 6 * 30.44, "minimo_medidas": 2,
                   "minimo_dias_entre_extremos": 30, "extremos_incluidos": True},
    "softmax": {"restar_max_con_cero": True},
}

_T, _A, _AL = PARAMETROS["tiempo"], PARAMETROS["aplicabilidad"], PARAMETROS["alsfrs"]
_VC, _PE, _IN = PARAMETROS["capacidad_vital"], PARAMETROS["peso"], PARAMETROS["inicio_sintomas"]
_DF, _PD = PARAMETROS["dfs"], PARAMETROS["pendientes"]
DIAS_MES = _T["dias_por_mes"]
HMAX = _T["horizonte_max_meses"]
VENTANA_VC = _VC["ventana_dias"]
VENTANA_PESO = _PE["ventana_dias"]
VENTANA_PENDIENTE = _PD["ventana_dias"]
SPAN_MIN_PENDIENTE = _PD["minimo_dias_entre_extremos"]
MIN_MEDIDAS_PENDIENTE = _PD["minimo_medidas"]
VC_MIN, VC_MAX = _VC["intento_min_pct"], _VC["intento_max_pct"]
SALTO_PESO = _PE["salto_max_relativo"]
LB_A_KG = _PE["factor_a_kg"]["lb"]
ONSET_MIN, ONSET_MAX = _IN["dia_inicio_min"], _IN["dia_inicio_max"]
ITEMS = _AL["items"]
CATEGORIAS = motor.CATEGORIAS


def _falta(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


def _media(vals):
    vals = [float(v) for v in vals if not _falta(v)]
    return sum(vals) / len(vals) if vals else None


def _suma(valores):
    return sum(valores) if all(not _falta(x) for x in valores) else None


# --------------------------------------------------------------------------- #
# Derivación
# --------------------------------------------------------------------------- #
def _es_gastro(reg):
    it = reg.get("items") or {}
    return ((not _falta(it.get("q3")) and it["q3"] <= _A["gastrostomia_q3_max"])
            or (_A["gastrostomia_si_q5b_informado"] and not _falta(it.get("q5b")))
            or (_A["gastrostomia_si_casilla"] and bool(reg.get("gastrostomia"))))


def _es_vni(reg):
    it = reg.get("items") or {}
    return ((not _falta(it.get("q12")) and it["q12"] <= _A["vni_r3_max"])
            or (_A["vni_si_casilla"] and bool(reg.get("vni"))))


def _visitas_alsfrs(registros):
    """Agrupa por día los registros con datos del ALSFRS-R."""
    por_dia = {}
    for r in registros:
        tiene = any(not _falta((r.get("items") or {}).get(q)) for q in ITEMS) or \
            any(not _falta(r.get(k)) for k in ("bulbar", "respiratoria", "total"))
        if tiene:
            por_dia.setdefault(float(r["dia"]), []).append(r)
    visitas = []
    for dia in sorted(por_dia):
        rs = por_dia[dia]
        evt_g = any(_es_gastro(r) for r in rs)        # marcas ANTES de promediar
        evt_v = any(_es_vni(r) for r in rs)
        items = {q: _media([(r.get("items") or {}).get(q) for r in rs]) for q in ITEMS}
        q5 = next((items[q] for q in _AL["q5_orden"] if not _falta(items[q])), None)
        valores = {**items, "q5": q5}
        total = _media([r.get("total") for r in rs])
        suma = _suma([valores[q] for q in _AL["items_total"]])
        total_calc = total is None and suma is not None
        if total is None:
            total = suma
        if total is not None and not (_AL["total_min"] <= total <= _AL["total_max"]):
            total = None
        bulbar = _suma([items[q] for q in _AL["items_bulbar"]])
        if bulbar is None:
            bulbar = _media([r.get("bulbar") for r in rs])
        resp = _suma([items[q] for q in _AL["items_respiratoria"]])
        if resp is None:
            resp = _media([r.get("respiratoria") for r in rs])
        visitas.append({"dia": dia, "n_registros": len(rs), "evt_gastro": evt_g, "evt_vni": evt_v,
                        "items": items, "bulbar": bulbar, "respiratoria": resp,
                        "total": total, "total_calculado": total_calc,
                        "autoinforme": any(r.get("autoinforme") for r in rs)})
    return visitas


def _serie_vc(registros):
    """{(día, tipo): máximo de intentos válidos}; descartados = nº de intentos fuera de rango."""
    serie, descartados = {}, 0
    for r in registros:
        intentos = r.get("vc_intentos")
        if intentos is None and not _falta(r.get("vc")):
            intentos = [r["vc"]]
        if not intentos or not r.get("vc_tipo"):
            continue
        validos = [float(x) for x in intentos if not _falta(x) and VC_MIN <= x <= VC_MAX]
        descartados += sum(1 for x in intentos if not _falta(x) and not VC_MIN <= x <= VC_MAX)
        if validos:
            k = (float(r["dia"]), r["vc_tipo"])
            serie[k] = max(validos + ([serie[k]] if k in serie else []))
    return serie, descartados


def _serie_peso(registros):
    """Lista ordenada de (día, kg, aceptado) tras unidades, media diaria y filtro de saltos."""
    medidas = [(float(r["dia"]), float(r["peso"]), (r.get("peso_unidad") or "").strip().lower() or None)
               for r in registros if not _falta(r.get("peso")) and r["peso"] > _PE["minimo_exclusivo"]]
    unidades = _PE["unidades"]
    explicitas = [unidades.get(u) for _, _, u in medidas if unidades.get(u)]
    if explicitas:
        c = Counter(explicitas)
        maximas = [u for u in c if c[u] == max(c.values())]
        moda = _PE["desempate_unidad"] if _PE["desempate_unidad"] in maximas else sorted(maximas)[0]
    else:
        moda = _PE["unidad_si_ninguna"]
    por_dia = {}
    for d, w, u in medidas:
        unidad = unidades.get(u) or moda
        por_dia.setdefault(d, []).append(w * _PE["factor_a_kg"][unidad])
    serie, ref = [], None
    for d in sorted(por_dia):
        w = sum(por_dia[d]) / len(por_dia[d])
        ok = ref is None or abs(w / ref - 1) <= SALTO_PESO
        if ok:
            ref = w
        serie.append((d, w, ok))
    return serie


def _ultimo(puntos, dia, ventana):
    """Último (día, valor) con día en [dia - ventana, dia] (como merge_asof backward + tolerancia)."""
    previos = [p for p in puntos if p[0] <= dia]
    if not previos:
        return None
    ult = max(previos, key=lambda p: p[0])
    return ult if dia - ult[0] <= ventana else None


def pendiente(puntos, dia, ventana=VENTANA_PENDIENTE):
    """MCO (unidades/mes) con (día, valor) en [dia - ventana, dia]; mínimos de PARAMETROS."""
    pts = sorted(p for p in puntos if dia - ventana <= p[0] <= dia and not _falta(p[1]))
    if len(pts) < MIN_MEDIDAS_PENDIENTE or pts[-1][0] - pts[0][0] < SPAN_MIN_PENDIENTE:
        return None
    xs = np.array([p[0] for p in pts]) / DIAS_MES
    ys = np.array([p[1] for p in pts], float)
    xc = xs - xs.mean()
    return float((xc * (ys - ys.mean())).sum() / (xc * xc).sum())


def derivar(paciente):
    """Devuelve una lista (una por visita ALSFRS) con variables derivadas, x del modelo y avisos.
    Formato de entrada: ver web/model/README.md y MODEL_SPEC.md §4."""
    regs = paciente["registros"]
    visitas = _visitas_alsfrs(regs)
    serie_vc, vc_desc = _serie_vc(regs)
    tipo_pref, tipo_alt = _VC["preferencia_tipo"]
    fvc = sorted((d, v) for (d, t), v in serie_vc.items() if t == tipo_pref)
    svc = sorted((d, v) for (d, t), v in serie_vc.items() if t == tipo_alt)
    dias_vc = sorted({d for d, _ in fvc} | {d for d, _ in svc})
    diaria_vc = [(d, dict(fvc).get(d, dict(svc).get(d))) for d in dias_vc]   # tipo preferente si existe ese día
    peso = _serie_peso(regs)
    aceptados = [(d, w) for d, w, ok in peso if ok]
    base = aceptados[0][1] if aceptados else None
    m0 = paciente.get("meses_inicio_primera")
    dia_inicio = None if _falta(m0) else -float(m0) * DIAS_MES
    inicio_ok = dia_inicio is not None and ONSET_MIN <= dia_inicio <= ONSET_MAX
    puntos_bulbar = [(v["dia"], v["bulbar"]) for v in visitas]
    sexo = {"mujer": 1.0, "hombre": 0.0}.get(paciente.get("sexo"))
    inicio = paciente.get("inicio") or "desconocido"
    out, evento_previo = [], False
    for v in visitas:
        d = v["dia"]
        evento_previo = evento_previo or v["evt_gastro"] or v["evt_vni"]
        uf, us = _ultimo(fvc, d, VENTANA_VC), _ultimo(svc, d, VENTANA_VC)
        vc, vc_tipo = (uf[1], tipo_pref) if uf else ((us[1], tipo_alt) if us else (None, None))
        up = _ultimo(aceptados, d, VENTANA_PESO)
        meses = (d - dia_inicio) / DIAS_MES if inicio_ok else None
        x = {"bulbar": v["bulbar"], "respiratoria": v["respiratoria"], "vc": vc, "vc_tipo": vc_tipo,
             "peso_pct_cambio": (up[1] / base - 1) * _PE["factor_porcentaje"] if up else None,
             "dfs": ((_DF["puntuacion_max"] - v["total"]) / meses
                     if v["total"] is not None and meses is not None
                     and meses > _DF["meses_min_exclusivo"] else None),
             "pend_bulbar": pendiente(puntos_bulbar, d), "pend_vc": pendiente(diaria_vc, d),
             "edad": paciente.get("edad"), "meses_desde_inicio": meses, "sexo_mujer": sexo,
             "inicio_bulbar": inicio}
        avisos = []
        if evento_previo:
            avisos.append({"codigo": "no_aplica",
                           "detalle": "gastrostomia" if v["evt_gastro"] else
                           ("vni" if v["evt_vni"] else "evento_en_visita_anterior")})
        if v["autoinforme"]:
            avisos.append({"codigo": "autoinforme"})
        if dia_inicio is not None and not inicio_ok:
            avisos.append({"codigo": "inicio_no_plausible"})
        if x["dfs"] is None:
            avisos.append({"codigo": "sin_dfs"})
        if vc is None and any(p[0] <= d for p in fvc + svc):
            avisos.append({"codigo": "dato_antiguo", "variable": "vc"})
        if up is None and any(p[0] <= d for p in aceptados):
            avisos.append({"codigo": "dato_antiguo", "variable": "peso"})
        if any(not ok and pd_ <= d for pd_, _, ok in peso):
            avisos.append({"codigo": "peso_salto_descartado"})
        for var in ("pend_bulbar", "pend_vc"):
            if x[var] is None:
                avisos.append({"codigo": "pendiente_no_calculable", "variable": var})
        out.append({"dia": d, "visita": v, "x": x, "aplica": not evento_previo, "avisos": avisos,
                    "vc_intentos_descartados_paciente": vc_desc})
    return out


# --------------------------------------------------------------------------- #
# Predicción con todos los intermedios
# --------------------------------------------------------------------------- #
def predecir(x, modelo, offsets=None):
    """Intermedios completos para una visita que aplica.
    offsets (opcional): perfil de centro, {categoría: δ_k}; δ_k se suma a η_k en todos los meses
    (equivale a β0_k + δ_k). Con offsets=None el cálculo es exactamente el de siempre."""
    beta = motor._beta(modelo)
    delta = None if offsets is None else np.array([float(offsets.get(c, 0.0)) for c in CATEGORIAS[1:]])
    disenos, etas, ps, S, cif = [], [], [], [], []
    acum, s_prev = np.zeros(len(CATEGORIAS)), 1.0
    for s in range(1, HMAX + 1):
        X = motor.vector_diseno(x, modelo, s)
        eta = X @ beta
        if delta is not None:
            eta = eta + delta
        e = np.exp(np.concatenate([[0.0], eta]) - max(0.0, eta.max()))
        p = e / e.sum()
        acum[1:] += s_prev * p[1:]
        s_prev *= p[0]
        disenos.append(X.tolist()); etas.append(eta.tolist()); ps.append(p.tolist())
        S.append(s_prev); cif.append(acum[1:].tolist())
    cif = np.array(cif)
    i_vni, i_ambos = CATEGORIAS.index("solo_vni") - 1, CATEGORIAS.index("ambos") - 1
    return {"diseno_por_mes": disenos, "eta_por_mes": etas, "p_por_mes": ps, "S": S,
            "cif": cif.tolist(), "p_respiracion_antes_o_a_la_vez": (cif[:, i_vni] + cif[:, i_ambos]).tolist(),
            "contribuciones": {c: motor.contribuciones(x, modelo, c) for c in CATEGORIAS[1:]},
            # Las contribuciones frente a la referencia y Δη entre visitas no dependen de δ (se cancela)
            **({} if delta is None else {"offsets": dict(zip(CATEGORIAS[1:], delta.tolist()))})}


def fuera_de_rango(x, modelo):
    return [{"codigo": "fuera_rango", "variable": v, "valor": val, "p1": lo, "p99": hi}
            for v, val, lo, hi in motor.fuera_de_rango(x, modelo)]


def delta_eta(xa, xb, modelo, s=1):
    """Δη por causa entre dos visitas (el horizonte se cancela; s no influye) y su descomposición."""
    beta = motor._beta(modelo)
    dx = motor.vector_diseno(xb, modelo, s) - motor.vector_diseno(xa, modelo, s)
    return {c: {"total": float(dx @ beta[:, j]),
                "por_variable": {v: float(b * d) for v, b, d in
                                 zip(modelo["variables"], beta[:, j], dx) if d != 0}}
            for j, c in enumerate(CATEGORIAS[1:])}

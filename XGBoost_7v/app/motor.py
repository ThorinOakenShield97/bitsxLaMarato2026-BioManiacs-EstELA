"""
motor.py — Adaptador entre la app y el XGBoost M3 de `predict.py`. No depende de Streamlit.

Responsabilidades:
  1. Calcular, para cada visita y solo con los datos disponibles hasta ese día, las siete
     entradas exactas del modelo (`predict.FEATURES`).
  2. Comprobar la elegibilidad ANTES de predecir: el modelo solo estima el primer evento, así
     que deja de aplicarse desde la primera visita en la que consta gastrostomía, Q3 <= 1,
     Q5b, asistencia ventilatoria o Q12 <= 3.
  3. Llamar a `Model.predict` (validación y horizontes 3/6/12 m) y a `Model.risks` (curvas de
     12 meses, ya acumuladas).

Estructura de una persona (solo en la sesión; usar alias, nunca datos identificativos):
    {"alias": str, "edad": años basales | None,
     "meses_inicio_primera": meses desde los primeros síntomas en la primera visita | None,
     "visitas": [visita, ...]}
Estructura de una visita:
    {"mes": meses desde la primera visita (0 = primera),
     "fuente": "subescalas" | "items" | "cuestionario",
     "bulbar", "respiratoria", "motora": subescalas (solo si fuente == "subescalas"),
     "items": {"q1".."q12": 0-4, "q5b": bool} (si fuente es "items" o "cuestionario"),
     "fvc", "svc": % del previsto medido ese día | None, "peso": kg medido ese día | None,
     "gastrostomia", "ventilacion": bool, antecedentes declarados en esta visita}
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from predict import FEATURES, LABELS, LIMITS, Model  # noqa: E402

DIAS_MES = 30.44
VENTANA_VC = 90      # días
VENTANA_PESO = 60    # días
PESO_VALIDO = (20.0, 300.0)
VC_VALIDA = (10.0, 200.0)
CAMBIO_PESO_MAX = 30.0
HORIZONTES = (3, 6, 12)

BULBAR = ("q1", "q2", "q3")
RESPIRATORIA = ("q10", "q11")              # Q12 se excluye: solo sirve para la elegibilidad
MOTORA = ("q4", "q6", "q7", "q8", "q9")    # Q5 se excluye

NOMBRES = {
    "edad": "Edad basal",
    "meses_inicio": "Meses desde los primeros síntomas",
    "bulbar": "Bulbar (Q1+Q2+Q3)",
    "respiratoria": "Respiratoria (Q10+Q11)",
    "motora": "Motora (Q4+Q6+Q7+Q8+Q9)",
    "vc": "Capacidad vital (% previsto)",
    "cambio_peso": "Cambio de peso (%)",
}
UNIDADES = {"edad": "años", "meses_inicio": "meses", "bulbar": "/12", "respiratoria": "/8",
            "motora": "/20", "vc": "%", "cambio_peso": "%"}


def falta(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


def cargar_modelo():
    return Model()


# --------------------------------------------------------------------------- #
# Subescalas
# --------------------------------------------------------------------------- #
def _suma(items, claves):
    vals = [items.get(k) for k in claves]
    return None if any(falta(v) for v in vals) else int(sum(vals))


def subescalas(items):
    """Bulbar, respiratoria (0-8) y motora (0-20) a partir de los ítems. Si falta un ítem,
    solo queda ausente la subescala a la que pertenece."""
    items = items or {}
    return {"bulbar": _suma(items, BULBAR), "respiratoria": _suma(items, RESPIRATORIA),
            "motora": _suma(items, MOTORA)}


def subescalas_visita(v):
    if v.get("fuente") in ("items", "cuestionario"):
        return subescalas(v.get("items"))
    return {k: (None if falta(v.get(k)) else v[k]) for k in ("bulbar", "respiratoria", "motora")}


# --------------------------------------------------------------------------- #
# Elegibilidad
# --------------------------------------------------------------------------- #
def motivos_visita(v):
    """Señales de evento registradas en esta visita concreta."""
    m = []
    items = v.get("items") or {}
    if v.get("gastrostomia"):
        m.append("consta gastrostomía o alimentación por sonda")
    if not falta(items.get("q3")) and items["q3"] <= 1:
        m.append("deglución Q3 ≤ 1")
    if items.get("q5b"):
        m.append("Q5 respondido como Q5b (con gastrostomía)")
    if v.get("ventilacion"):
        m.append("consta asistencia ventilatoria")
    if not falta(items.get("q12")) and items["q12"] <= 3:
        m.append("insuficiencia respiratoria Q12 ≤ 3")
    return m


def ordenar(visitas):
    return sorted(visitas, key=lambda v: v["mes"])


def elegibilidad(visitas):
    """Para cada visita ordenada: elegible, motivos y mes en que se registró el primer evento.
    Una vez registrada una señal, todas las visitas posteriores dejan de ser elegibles."""
    out, desde, motivos = [], None, []
    for v in ordenar(visitas):
        aqui = motivos_visita(v)
        if desde is None and aqui:
            desde, motivos = v["mes"], aqui
        out.append({"elegible": desde is None, "desde_mes": desde,
                    "motivos": list(motivos) if desde is not None else []})
    return out


# --------------------------------------------------------------------------- #
# Entradas del modelo por visita
# --------------------------------------------------------------------------- #
def _ultimo(vis, clave, i, ventana, rango):
    """Índice de la medida válida más reciente de `clave` en [día_i - ventana, día_i]."""
    dia = vis[i]["mes"] * DIAS_MES
    for j in range(i, -1, -1):
        val = vis[j].get(clave)
        if falta(val) or not rango[0] <= val <= rango[1]:
            continue
        if dia - vis[j]["mes"] * DIAS_MES <= ventana:
            return j
        return None
    return None


def _n(x):
    """Número con coma decimal y sin ceros sobrantes."""
    return f"{x:g}".replace(".", ",")


def _hace(dias):
    dias = round(dias)
    return "de esta visita" if dias == 0 else f"de hace {dias} días"


def entradas_por_visita(persona):
    """Lista ordenada con, para cada visita: `entrada` (dict con las 7 claves, números nativos
    o None) y `origen` (texto breve con la procedencia de cada valor)."""
    vis = ordenar(persona["visitas"])
    edad = persona.get("edad")
    m0 = persona.get("meses_inicio_primera")
    out = []
    for i, v in enumerate(vis):
        dia = v["mes"] * DIAS_MES
        e, o = {}, {}
        e["edad"] = None if falta(edad) else float(edad)
        o["edad"] = "ficha basal" if e["edad"] is not None else "sin dato"
        if falta(m0):
            e["meses_inicio"], o["meses_inicio"] = None, "fecha de inicio desconocida"
        else:
            e["meses_inicio"] = round(float(m0) + float(v["mes"]), 2)
            o["meses_inicio"] = f"{_n(m0)} en la primera visita + {_n(v['mes'])} transcurridos"
        sub = subescalas_visita(v)
        etiqueta = {"subescalas": "subescala introducida", "items": "suma de ítems",
                    "cuestionario": "cuestionario simplificado"}.get(v.get("fuente"), "")
        for k in ("bulbar", "respiratoria", "motora"):
            e[k] = None if falta(sub[k]) else float(sub[k])
            o[k] = etiqueta if e[k] is not None else "falta algún ítem o la subescala"
        # Capacidad vital: FVC más reciente en 90 días; si no hay, SVC de esa ventana.
        jf = _ultimo(vis, "fvc", i, VENTANA_VC, VC_VALIDA)
        js = None if jf is not None else _ultimo(vis, "svc", i, VENTANA_VC, VC_VALIDA)
        if jf is not None:
            e["vc"] = float(vis[jf]["fvc"])
            o["vc"] = f"FVC {_hace(dia - vis[jf]['mes'] * DIAS_MES)}"
        elif js is not None:
            e["vc"] = float(vis[js]["svc"])
            o["vc"] = f"SVC {_hace(dia - vis[js]['mes'] * DIAS_MES)} (sin FVC en 90 días)"
        else:
            e["vc"], o["vc"] = None, "sin FVC ni SVC en los últimos 90 días"
        # Peso: último de hasta 60 días frente al primer peso válido.
        base = next((j for j in range(i + 1) if not falta(vis[j].get("peso"))
                     and PESO_VALIDO[0] <= vis[j]["peso"] <= PESO_VALIDO[1]), None)
        jp = _ultimo(vis, "peso", i, VENTANA_PESO, PESO_VALIDO)
        if base is None:
            e["cambio_peso"], o["cambio_peso"] = None, "sin peso de referencia"
        elif jp is None:
            e["cambio_peso"], o["cambio_peso"] = None, "sin peso en los últimos 60 días"
        else:
            cambio = 100 * (vis[jp]["peso"] / vis[base]["peso"] - 1)
            if abs(cambio) > CAMBIO_PESO_MAX:
                e["cambio_peso"] = None
                o["cambio_peso"] = f"cambio de {_n(round(cambio, 1))} %, fuera de ±30 %: se descarta"
            else:
                e["cambio_peso"] = round(cambio, 3)
                o["cambio_peso"] = (f"{_n(vis[jp]['peso'])} kg {_hace(dia - vis[jp]['mes'] * DIAS_MES)}"
                                    f" frente a {_n(vis[base]['peso'])} kg del mes {_n(vis[base]['mes'])}")
        out.append({"mes": v["mes"], "visita": v, "entrada": e, "origen": o})
    return out


def fuera_de_limites(entrada):
    """Claves cuyo valor queda fuera de `predict.LIMITS`."""
    return [k for k, (lo, hi) in zip(FEATURES, LIMITS)
            if entrada.get(k) is not None and not lo <= entrada[k] <= hi]


# --------------------------------------------------------------------------- #
# Predicción
# --------------------------------------------------------------------------- #
def predecir(modelo, entrada):
    """Valida con `Model.predict` y devuelve horizontes, curva 12x5 y etiqueta experimental."""
    res = modelo.predict(dict(entrada), thresholds=True)
    curva = modelo.risks([[entrada[k] if entrada[k] is not None else float("nan")
                           for k in FEATURES]])[0]
    return {"horizontes": {h: res[f"{h}m"] for h in HORIZONTES}, "curva": curva,
            "etiqueta_6m": res["clase_experimental_6m"]}


def ventilacion_antes_o_a_la_vez(probs):
    """Resumen separado: ventilación primero + ambas en la misma visita."""
    return probs["ventilacion"] + probs["ambas"]


def calcular(modelo, persona):
    """Resultado por visita: entradas, origen, elegibilidad y predicción (o motivo de no hacerla)."""
    filas = entradas_por_visita(persona)
    for fila, eleg in zip(filas, elegibilidad(persona["visitas"])):
        fila.update(eleg)
        fila["pred"], fila["error"] = None, None
        if not eleg["elegible"]:
            continue
        if all(fila["entrada"][k] is None for k in FEATURES):
            fila["error"] = "La visita no tiene ningún dato utilizable."
            continue
        fuera = fuera_de_limites(fila["entrada"])
        if fuera:
            fila["error"] = ("Valores fuera del intervalo admitido: " + ", ".join(NOMBRES[k] for k in fuera)
                             + ". Revise esos datos y vuelva a guardar la visita.")
            continue
        fila["pred"] = predecir(modelo, fila["entrada"])
    return filas


def ultima_con_prediccion(filas):
    return next((f for f in reversed(filas) if f["pred"] is not None), None)


def reparto_100(probs, claves=LABELS):
    """Redondeo a enteros que suman 100 (método del resto mayor)."""
    crudo = {k: 100 * probs[k] for k in claves}
    base = {k: int(math.floor(v)) for k, v in crudo.items()}
    for k in sorted(crudo, key=lambda k: crudo[k] - base[k], reverse=True)[:100 - sum(base.values())]:
        base[k] += 1
    return base

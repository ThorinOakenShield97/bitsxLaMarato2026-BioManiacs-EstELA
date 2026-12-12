"""
app.py — ¿Qué se registrará primero? Apoyo a la conversación sobre nutrición y respiración en ELA.

Arranque (desde XGBoost_7v_model/):
    python -m streamlit run app/app.py --server.address localhost --server.port 8501

Usa solo predict.py y artifacts/ a través de app/motor.py. No lee datos clínicos ni archivos
externos. Lo que se introduce vive solo en la sesión del navegador: no se guarda ni se envía.
"""
import copy
import html
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import ejemplos
import motor
from motor import FEATURES, LABELS, NOMBRES

# --------------------------------------------------------------------------- #
# Sistema visual
# --------------------------------------------------------------------------- #
TINTA, TINTA_2, LINEA, FONDO = "#172B3A", "#4A5B66", "#C9D3CF", "#F5F7F6"
FUENTE = "Atkinson Hyperlegible Next, system-ui, sans-serif"
# Okabe-Ito: distinguibles con daltonismo. Siempre acompañados de texto.
COLOR = {"sin_evento": "#CDD5D9", "gastrostomia": "#009E73", "ventilacion": "#0072B2",
         "ambas": "#E69F00", "muerte": "#4F5B66"}
TRAZO = {"gastrostomia": "solid", "ventilacion": "dash", "ambas": "dot", "muerte": "dashdot"}
NOMBRE = {"sin_evento": "Sin evento registrado", "gastrostomia": "Gastrostomía primero",
          "ventilacion": "Ventilación primero", "ambas": "Ambas en la misma visita",
          "muerte": "Fallecimiento sin evento previo"}
ORDEN = ["gastrostomia", "ventilacion", "ambas", "muerte", "sin_evento"]
EVENTOS = ["gastrostomia", "ventilacion", "ambas", "muerte"]
FAMILIA = {
    "gastrostomia": "tendrían registrada primero una sonda para alimentarse (gastrostomía)",
    "ventilacion": "tendrían registrada primero ayuda para respirar (ventilación)",
    "ambas": "tendrían registradas las dos ayudas en la misma visita",
    "muerte": "fallecerían sin que constara antes ninguna de las dos",
    "sin_evento": "seguirían sin que conste ninguna de las dos",
}
NOTA_ESCALA = ("Cuestionario simplificado con una redacción breve de la escala ALSFRS-R. "
               "No es la versión validada y las respuestas propias pueden diferir de las del equipo.")
LIMITE = ("Estimación con datos de ensayos clínicos (PRO-ACT) y validación solo interna. "
          "No indica el momento de ninguna intervención ni sustituye el criterio clínico.")

ITEMS = [  # (clave, título, opciones de 4 = normal a 0 = máxima afectación)
    ("q1", "Habla", ["Normal", "Alteraciones que se notan", "Se me entiende si repito",
                     "Me apoyo en otras formas de comunicarme", "He perdido el habla útil"]),
    ("q2", "Saliva", ["Normal", "Algo más de saliva; puedo babear por la noche",
                      "Bastante saliva; babeo un poco", "Mucha saliva; babeo a veces",
                      "Babeo mucho; necesito un pañuelo siempre"]),
    ("q3", "Tragar", ["Normal", "A veces me atraganto", "He cambiado la textura de la comida",
                      "Necesito alimentación por sonda como complemento",
                      "No como nada por boca, solo por sonda"]),
    ("q4", "Escribir a mano", ["Normal", "Lento o descuidado, pero se lee todo",
                               "No se leen todas las palabras",
                               "Puedo coger el bolígrafo pero no escribir", "No puedo coger el bolígrafo"]),
    ("q5", "Cortar la comida y usar cubiertos", ["Normal", "Algo lento y torpe, sin ayuda",
                                                 "Corto casi todo, lento y con algo de ayuda",
                                                 "Me la tienen que cortar; como solo, despacio",
                                                 "Me tienen que dar de comer"]),
    ("q6", "Vestirse y asearse", ["Normal", "Solo, con esfuerzo o más despacio",
                                  "Ayuda a veces o con adaptaciones", "Necesito ayuda", "Dependo por completo"]),
    ("q7", "Darse la vuelta en la cama", ["Normal", "Algo lento y torpe, sin ayuda",
                                          "Solo, con mucha dificultad", "Empiezo pero no termino solo",
                                          "No puedo"]),
    ("q8", "Caminar", ["Normal", "Algo de dificultad", "Camino con ayuda",
                       "Muevo las piernas pero no camino", "No muevo las piernas"]),
    ("q9", "Subir escaleras", ["Normal", "Lento", "Algo inestable o me canso", "Necesito ayuda",
                               "No puedo"]),
    ("q10", "Falta de aire", ["No", "Al caminar", "Al comer, bañarme o vestirme",
                              "En reposo, sentado o tumbado", "Mucha; se plantea ayuda para respirar"]),
    ("q11", "Respirar tumbado", ["Sin problema", "Me cuesta algo dormir; uso hasta 2 almohadas",
                                 "Necesito más de 2 almohadas", "Solo puedo dormir sentado",
                                 "No puedo dormir"]),
    ("q12", "Ayuda para respirar", ["No uso", "Uso a ratos (BiPAP)", "Uso continuo por la noche",
                                    "Uso continuo día y noche", "Ventilación invasiva (traqueostomía)"]),
]
ITEM = {q: (t, o) for q, t, o in ITEMS}


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #
@st.cache_resource
def modelo():
    return motor.cargar_modelo()


def e(x):
    return html.escape(str(x), quote=True)


def num(x, dec=0):
    return f"{x:.{dec}f}".replace(".", ",")


def pct(p, dec=0):
    return f"{num(100 * p, dec)}\u00a0%"


def mes_txt(m):
    return f"mes {num(m, 1).removesuffix(',0')}"


def valor_txt(k, v):
    if v is None:
        return "Sin dato"
    if k == "cambio_peso":
        return f"{'+' if v > 0 else ''}{num(v, 1)} %".replace("-", "−")
    if k == "vc":
        return f"{num(v)} %"
    if k == "meses_inicio":
        return f"{num(v, 1).removesuffix(',0')}\u00a0meses"
    if k == "edad":
        return f"{num(v)}\u00a0años"
    return f"{num(v)} de {motor.UNIDADES[k].lstrip('/')}"


def calcular(persona):
    return motor.calcular(modelo(), persona)


def estilo():
    st.markdown(f"""
<style>
.block-container {{ padding-top: 2rem; padding-bottom: 3rem; max-width: 1180px; }}
h1 {{ letter-spacing: -0.01em; }}
h1, h2, h3 {{ text-wrap: balance; }}
.meta, .entradilla {{ overflow-wrap: anywhere; }}
.entradilla {{ font-size: 1.15rem; color: {TINTA_2}; max-width: 46rem; margin: -0.4rem 0 1.2rem; }}
.barra {{ display: flex; height: 2.6rem; border-radius: 6px; overflow: hidden;
          border: 1px solid {LINEA}; background: {COLOR['sin_evento']}; margin: 0.4rem 0 0.9rem; }}
.barra.mini {{ height: 1.1rem; margin: 0.35rem 0; border-radius: 4px; }}
.barra span {{ display: block; height: 100%; }}
.barra span + span {{ box-shadow: inset 2px 0 0 #FFFFFF; }}
.leyenda {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(7.5rem, 1fr));
            gap: 0.6rem 1rem; margin: 0 0 0.6rem; padding: 0; list-style: none; }}
.leyenda li {{ display: grid; grid-template-columns: 0.9rem 1fr; column-gap: 0.5rem; align-items: start; }}
.leyenda .muestra {{ width: 0.9rem; height: 0.9rem; border-radius: 3px; align-self: center;
                     border: 1px solid rgba(23,43,58,0.25); }}
.leyenda .cifra {{ grid-column: 2; font-size: 1.9rem; font-weight: 700; line-height: 1.1;
                   font-variant-numeric: tabular-nums; }}
.leyenda .rotulo {{ grid-column: 2; color: {TINTA_2}; font-size: 0.95rem; line-height: 1.3; }}
.resumen {{ border-left: 4px solid {COLOR['ventilacion']}; padding: 0.35rem 0 0.35rem 0.9rem;
            margin: 0.4rem 0 1rem; max-width: 46rem; }}
.meta {{ color: {TINTA_2}; font-size: 0.95rem; margin: 0; }}
.pictograma {{ display: grid; grid-template-columns: repeat(10, 1fr); gap: 3px; max-width: 24rem; }}
.pictograma svg {{ width: 100%; height: auto; display: block; }}
.familia {{ font-size: 1.2rem; line-height: 1.55; list-style: none; padding: 0; margin: 0; }}
.familia li {{ display: grid; grid-template-columns: 1rem 1fr; gap: 0.6rem; margin-bottom: 0.7rem; }}
.familia .muestra {{ width: 1rem; height: 1rem; border-radius: 3px; margin-top: 0.4rem;
                     border: 1px solid rgba(23,43,58,0.25); }}
.preguntas {{ font-size: 1.1rem; line-height: 1.6; }}
td, th {{ font-variant-numeric: tabular-nums; }}
div[role="radiogroup"] label {{ min-height: 44px; align-items: center; padding: 0.15rem 0; }}
.stButton button, .stDownloadButton button, .stFormSubmitButton button {{ min-height: 44px; }}
@media (max-width: 640px) {{
  .block-container {{ padding-left: 1rem; padding-right: 1rem; }}
  .leyenda .cifra {{ font-size: 1.5rem; }}
  .familia {{ font-size: 1.05rem; }}
}}
</style>""", unsafe_allow_html=True)


def barra_html(probs, mini=False, etiqueta=None):
    partes = "".join(f'<span style="width:{100 * probs[k]:.2f}%;background:{COLOR[k]}"></span>'
                     for k in ORDEN[:-1])
    texto = etiqueta or ", ".join(f"{NOMBRE[k]} {pct(probs[k])}" for k in ORDEN)
    return (f'<div class="barra{" mini" if mini else ""}" role="img" aria-label="{e(texto)}">'
            f'{partes}</div>')


def leyenda_html(probs):
    rep = motor.reparto_100(probs)
    return '<ul class="leyenda">' + "".join(
        f'<li><span class="muestra" style="background:{COLOR[k]}"></span>'
        f'<span class="cifra">{rep[k]}&nbsp;%</span><span class="rotulo">{e(NOMBRE[k])}</span></li>'
        for k in ORDEN) + "</ul>"


def plantilla(fig, alto):
    fig.update_layout(template="simple_white", height=alto, separators=", ",
                      font=dict(family=FUENTE, size=15, color=TINTA),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=8, r=8, t=36, b=8), hovermode="x unified",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None))
    fig.update_xaxes(gridcolor="#E1E7E4", showgrid=True, linecolor=LINEA)
    fig.update_yaxes(gridcolor="#E1E7E4", showgrid=True, linecolor=LINEA)
    return fig


CONFIG_GRAF = {"displaylogo": False, "modeBarButtonsToRemove": ["select2d", "lasso2d"]}


# --------------------------------------------------------------------------- #
# Gráficos
# --------------------------------------------------------------------------- #
def fig_curvas(curva, H):
    meses = list(range(0, 13))
    fig = go.Figure()
    for k in EVENTOS:
        j = LABELS.index(k)
        fig.add_trace(go.Scatter(
            x=meses, y=[0] + [100 * v for v in curva[:, j]], name=NOMBRE[k], mode="lines+markers",
            line=dict(color=COLOR[k], width=3, dash=TRAZO[k]), marker=dict(size=5),
            hovertemplate="%{y:.1f} %"))
    fig.add_vline(x=H, line_color=TINTA_2, line_width=1, line_dash="dot")
    fig.add_annotation(x=H, y=1, yref="paper", text=f"{H} meses", showarrow=False,
                       xanchor="left", xshift=4, font=dict(size=13, color=TINTA_2))
    plantilla(fig, 400)
    fig.update_xaxes(title_text="Meses desde esta visita", dtick=3, range=[0, 12.3])
    fig.update_yaxes(title_text="Probabilidad acumulada (%)", rangemode="tozero")
    fig.update_layout(legend=dict(y=1.08))
    return fig


def _marca_evento(fig, filas):
    corte = next((f for f in filas if not f["elegible"]), None)
    if corte:
        fig.add_vline(x=corte["mes"], line_color="#9B2C2C", line_dash="dash", line_width=1.5)
        fig.add_annotation(x=corte["mes"], y=1, yref="paper", text="Consta un evento", showarrow=False,
                           xanchor="right", xshift=-4, font=dict(size=13, color="#9B2C2C"))


def _eje_visitas(fig, filas):
    fig.update_xaxes(tickvals=[f["mes"] for f in filas],
                     ticktext=[num(f["mes"], 1).removesuffix(",0") for f in filas])


def fig_datos(filas):
    """Subescalas y capacidad vital por visita. Tonos neutros para no confundirlos con categorías."""
    meses = [f["mes"] for f in filas]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.14,
                        subplot_titles=("Subescalas ALSFRS-R (puntos)", "Capacidad vital (% previsto)"))
    for k, color, trazo, simbolo in [("bulbar", TINTA, "solid", "circle"),
                                     ("respiratoria", "#2F6F8F", "dash", "square"),
                                     ("motora", "#7A8791", "dot", "diamond")]:
        fig.add_trace(go.Scatter(x=meses, y=[f["entrada"][k] for f in filas], name=NOMBRES[k],
                                 mode="lines+markers", line=dict(color=color, width=3, dash=trazo),
                                 marker=dict(size=8, symbol=simbolo), hovertemplate="%{y:.0f}"),
                      row=1, col=1)
    fig.add_trace(go.Scatter(x=meses, y=[f["entrada"]["vc"] for f in filas], name="Capacidad vital",
                             mode="lines+markers", line=dict(color=TINTA, width=2), marker=dict(size=8),
                             hovertemplate="%{y:.0f} %", showlegend=False), row=2, col=1)
    plantilla(fig, 480)
    fig.update_annotations(font_size=14)
    _marca_evento(fig, filas)
    fig.update_yaxes(range=[0, 20.5], row=1, col=1)
    fig.update_yaxes(range=[0, 125], row=2, col=1)
    _eje_visitas(fig, filas)
    fig.update_xaxes(title_text="Meses desde la primera visita", row=2, col=1)
    fig.update_layout(legend=dict(y=1.1), margin=dict(t=70))
    return fig


def fig_prob_visitas(filas, H):
    meses = [f["mes"] for f in filas]
    fig = go.Figure()
    for k in EVENTOS:
        j = LABELS.index(k)
        fig.add_trace(go.Scatter(
            x=meses, y=[100 * f["pred"]["curva"][H - 1, j] if f["pred"] else None for f in filas],
            name=NOMBRE[k], mode="lines+markers", line=dict(color=COLOR[k], width=3, dash=TRAZO[k]),
            marker=dict(size=8), hovertemplate="%{y:.1f} %"))
    plantilla(fig, 360)
    _marca_evento(fig, filas)
    _eje_visitas(fig, filas)
    fig.update_xaxes(title_text="Meses desde la primera visita")
    fig.update_yaxes(title_text=f"Probabilidad a {H} meses (%)", rangemode="tozero")
    fig.update_layout(legend=dict(y=1.08), margin=dict(t=60))
    return fig


def persona_svg(color):
    return (f'<svg viewBox="0 0 24 40" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
            f'<circle cx="12" cy="6" r="5" fill="{color}"/>'
            f'<path d="M4 15 Q4 12 7 12 H17 Q20 12 20 15 V26 H17 V39 H13 V27 H11 V39 H7 V26 H4 Z" '
            f'fill="{color}"/></svg>')


# --------------------------------------------------------------------------- #
# Formularios
# --------------------------------------------------------------------------- #
def campos_items(clave):
    """Los 12 ítems con selectores. Sin respuesta = dato ausente (nunca cero)."""
    items = {}
    cols = st.columns(3)
    for n, (q, txt, ops) in enumerate(ITEMS):
        col = cols[n % 3]
        val = col.selectbox(f"{q.upper()} · {txt}", [4, 3, 2, 1, 0], index=None,
                            placeholder="Sin respuesta", key=f"{clave}_{q}",
                            format_func=lambda i, o=ops: f"{i} · {o[4 - i]}")
        items[q] = val
        if q == "q5":
            items["q5b"] = col.radio("Forma del ítem 5", ["Q5a · sin gastrostomía", "Q5b · con gastrostomía"],
                                     key=f"{clave}_q5b", horizontal=True).startswith("Q5b")
    return items


def formulario(pid=None):
    """Alta de una persona (pid None) o nueva visita de una persona existente."""
    nuevo = pid is None
    clave = "alta" if nuevo else f"vis_{pid}"
    with st.expander("Añadir una persona" if nuevo else "Añadir una visita"):
        modo = st.radio("Cómo introducir la escala", ["Subescalas", "Los 12 ítems ALSFRS-R"],
                        horizontal=True, key=f"modo_{clave}")
        with st.form(f"form_{clave}", clear_on_submit=False):
            if nuevo:
                alias = st.text_input("Alias", "Persona nueva", max_chars=40,
                                      help="Use un alias. No escriba nombres ni otros datos identificativos.")
                c1, c2 = st.columns(2)
                edad = c1.number_input("Edad basal (años)", 18, 100, value=None, step=1,
                                       placeholder="Sin dato")
                m0 = c2.number_input("Meses desde los primeros síntomas, hoy", 0.0, 600.0, value=None,
                                     step=1.0, placeholder="Fecha desconocida",
                                     help="Las visitas siguientes suman los meses transcurridos.")
                mes = 0.0
            else:
                p = st.session_state.pacientes[pid]
                ult = max(v["mes"] for v in p["visitas"])
                mes = st.number_input("Meses desde la primera visita", 0.0, 120.0, float(ult) + 3,
                                      step=1.0)
            st.markdown("**Escala funcional**")
            if modo == "Subescalas":
                c1, c2, c3 = st.columns(3)
                bulbar = c1.number_input("Bulbar, Q1+Q2+Q3 (0–12)", 0, 12, value=None, step=1,
                                         placeholder="Sin dato")
                resp = c2.number_input("Respiratoria, Q10+Q11 (0–8)", 0, 8, value=None, step=1,
                                       placeholder="Sin dato", help="Disnea y ortopnea. No incluya Q12.")
                mot = c3.number_input("Motora, Q4+Q6+Q7+Q8+Q9 (0–20)", 0, 20, value=None, step=1,
                                      placeholder="Sin dato", help="No incluya Q5 ni use el total.")
                items = None
            else:
                items = campos_items(clave)
            st.markdown("**Medidas de esta visita**")
            st.caption("Deje vacío lo que no se midió hoy. Se usará la FVC o SVC de los últimos 90 días "
                       "y el peso de los últimos 60.")
            c1, c2, c3 = st.columns(3)
            fvc = c1.number_input("FVC (% previsto)", 10.0, 200.0, value=None, step=1.0, placeholder="Sin dato")
            svc = c2.number_input("SVC (% previsto)", 10.0, 200.0, value=None, step=1.0, placeholder="Sin dato",
                                  help="Solo se usa si no hay FVC válida en 90 días.")
            peso = c3.number_input("Peso (kg)", 20.0, 300.0, value=None, step=0.5, placeholder="Sin dato")
            st.markdown("**Antecedentes hasta hoy**")
            gastro = st.checkbox("Consta gastrostomía o alimentación por sonda (Q3 ≤ 1)", key=f"g_{clave}")
            vent = st.checkbox("Consta asistencia ventilatoria, no invasiva o invasiva (Q12 ≤ 3)",
                               key=f"v_{clave}")
            ok = st.form_submit_button("Guardar visita", type="primary")
        if not ok:
            return
        visita = {"mes": float(mes), "fuente": "subescalas" if items is None else "items",
                  "fvc": fvc, "svc": svc, "peso": peso, "gastrostomia": gastro, "ventilacion": vent}
        if items is None:
            visita.update(bulbar=bulbar, respiratoria=resp, motora=mot)
        else:
            visita["items"] = items
        sub = motor.subescalas_visita(visita)
        if all(v is None for v in [*sub.values(), fvc, svc, peso]) and not (gastro or vent):
            st.error("La visita está vacía. Introduzca al menos una subescala, una medida o un antecedente.")
            return
        if nuevo:
            nid = f"N{len(st.session_state.pacientes) + 1}"
            while nid in st.session_state.pacientes:
                nid += "b"
            st.session_state.pacientes[nid] = {
                "alias": alias.strip() or "Persona nueva", "descripcion": "Añadida en esta sesión",
                "edad": edad, "meses_inicio_primera": m0, "visitas": [visita]}
            st.session_state.ir_a = nid
        else:
            reemplaza = any(v["mes"] == visita["mes"] for v in p["visitas"])
            p["visitas"] = [v for v in p["visitas"] if v["mes"] != visita["mes"]] + [visita]
            if reemplaza:
                st.toast(f"Se ha sustituido la visita del {mes_txt(mes)}.")
        st.rerun()


# --------------------------------------------------------------------------- #
# Vista Neurólogo
# --------------------------------------------------------------------------- #
def estado_txt(filas):
    ult = filas[-1]
    if not ult["elegible"]:
        previa = motor.ultima_con_prediccion(filas)
        txt = f"Consta un evento desde el {mes_txt(ult['desde_mes'])}. No se calcula desde entonces."
        return txt + (f" La barra es la estimación de la visita del {mes_txt(previa['mes'])}." if previa else "")
    if ult["error"]:
        return ult["error"]
    return f"Predicción desde la visita del {mes_txt(ult['mes'])}."


def seleccionar(pid):
    st.session_state.sel = pid


def panel(H):
    st.header("Personas en esta sesión", anchor=False)
    st.caption(f"Reparto del primer evento a {H} meses según la última predicción válida. "
               "Todas las personas de ejemplo son ficticias.")
    for pid, p in st.session_state.pacientes.items():
        filas = calcular(p)
        f = motor.ultima_con_prediccion(filas)
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 4, 1.6], vertical_alignment="center")
            n = len(p["visitas"])
            c1.markdown(f"**{e(p['alias'])}**  \n<p class='meta'>{e(p.get('descripcion', ''))}</p>",
                        unsafe_allow_html=True)
            with c2:
                if f:
                    probs = f["pred"]["horizontes"][H]
                    st.markdown(barra_html(probs, mini=True), unsafe_allow_html=True)
                    st.markdown(f"<p class='meta'>{pct(probs['sin_evento'])} sin evento, "
                                f"{pct(probs['gastrostomia'])} gastrostomía primero, "
                                f"{pct(probs['ventilacion'])} ventilación primero. "
                                f"{n} visita{'s' if n != 1 else ''}. {e(estado_txt(filas))}</p>",
                                unsafe_allow_html=True)
                else:
                    st.markdown(f"<p class='meta'>Sin predicción válida. {e(estado_txt(filas))}</p>",
                                unsafe_allow_html=True)
            actual = st.session_state.sel == pid
            if actual:
                c3.markdown("**Ficha abierta más abajo**")
            else:
                c3.button("Abrir ficha", key=f"abrir_{pid}", width="stretch",
                          on_click=seleccionar, args=(pid,))


def tabla_horizontes(pred):
    h = pred["horizontes"]
    filas = {NOMBRE[k]: [pct(h[m][k], 1) for m in (3, 6, 12)] for k in ORDEN}
    filas["Ventilación antes o en la misma visita (resumen)"] = [
        pct(motor.ventilacion_antes_o_a_la_vez(h[m]), 1) for m in (3, 6, 12)]
    return pd.DataFrame(filas, index=["3 meses", "6 meses", "12 meses"]).T


def tabla_datos(filas, i):
    f, prev = filas[i], (filas[i - 1] if i > 0 else None)
    out = []
    for k in FEATURES:
        v = f["entrada"][k]
        if prev is None or k == "edad":
            cambio = "—"
        elif v is None or prev["entrada"][k] is None:
            cambio = "No comparable"
        else:
            d = v - prev["entrada"][k]
            cambio = "Sin cambio" if abs(d) < 1e-9 else f"{'+' if d > 0 else '−'}{num(abs(d), 1).removesuffix(',0')}"
        out.append({"Dato": NOMBRES[k], "Valor": valor_txt(k, v), "Procedencia": f["origen"][k],
                    "Cambio frente a la visita anterior": cambio})
    return pd.DataFrame(out).set_index("Dato")


def ficha(pid, H, etiqueta):
    p = st.session_state.pacientes[pid]
    filas = calcular(p)
    st.divider()
    st.header(p["alias"], anchor=False)
    edad = "edad no indicada" if p.get("edad") is None else f"{num(p['edad'])} años"
    m0 = p.get("meses_inicio_primera")
    inicio = ("fecha de inicio desconocida" if m0 is None
              else f"{num(m0, 1).removesuffix(',0')} meses desde los síntomas en la primera visita")
    st.markdown(f"<p class='meta'>{e(p.get('descripcion', ''))}. {e(edad.capitalize())}, {e(inicio)}.</p>",
                unsafe_allow_html=True)

    opciones = list(range(len(filas)))
    i = st.segmented_control("Visita", opciones, default=opciones[-1], key=f"visita_{pid}_{len(filas)}",
                             format_func=lambda j: mes_txt(filas[j]["mes"]).capitalize())
    i = opciones[-1] if i is None else i
    f = filas[i]

    if not f["elegible"]:
        st.warning(f"**Desde el {mes_txt(f['desde_mes'])} consta: {'; '.join(f['motivos'])}.** "
                   "El modelo solo estima el primer evento, así que no calcula desde esa visita. "
                   "Las predicciones de visitas anteriores se mantienen.")
    elif f["error"]:
        st.error(f["error"])
    else:
        pred = f["pred"]
        probs = pred["horizontes"][H]
        st.subheader(f"Qué se registrará primero en los próximos {H} meses", anchor=False)
        st.markdown(barra_html(probs), unsafe_allow_html=True)
        st.markdown(leyenda_html(probs), unsafe_allow_html=True)
        vent = motor.ventilacion_antes_o_a_la_vez(probs)
        st.markdown(
            f"<div class='resumen'><b>Ventilación antes o en la misma visita que la gastrostomía: "
            f"{pct(vent)}</b><br><span class='meta'>Resumen aparte: ventilación primero "
            f"({pct(probs['ventilacion'])}) más ambas en la misma visita ({pct(probs['ambas'])}). "
            f"«Ambas» no indica el orden real.</span></div>", unsafe_allow_html=True)
        if etiqueta:
            st.info(f"**Etiqueta experimental a 6 meses: {NOMBRE[pred['etiqueta_6m']].lower()}.** "
                    "Usa cortes optimizados por F1 en la validación interna. No son límites clínicos "
                    "validados y la etiqueta puede no coincidir con la categoría más probable.")
        c1, c2 = st.columns([3, 2], gap="large")
        with c1:
            st.markdown("**Probabilidad acumulada mes a mes**")
            st.plotly_chart(fig_curvas(pred["curva"], H), width="stretch", config=CONFIG_GRAF)
        with c2:
            st.markdown("**Probabilidades por horizonte**")
            st.table(tabla_horizontes(pred))
            st.caption("Las cinco categorías son excluyentes y suman 100 %.")

    st.subheader(f"Datos utilizados en la visita del {mes_txt(f['mes'])}", anchor=False)
    st.table(tabla_datos(filas, i))
    st.caption("Son los datos que recibe el modelo y su evolución. No explican la estimación ni indican "
               "causalidad. Un dato ausente se completa internamente con la mediana del entrenamiento "
               "y un indicador de ausencia; nunca se trata como cero.")

    if len(filas) > 1:
        st.subheader("Evolución entre visitas", anchor=False)
        c1, c2 = st.columns(2, gap="large")
        with c1:
            st.markdown("**Datos de cada visita**")
            st.plotly_chart(fig_datos(filas), width="stretch", config=CONFIG_GRAF)
        with c2:
            st.markdown(f"**Estimación a {H} meses en cada visita**")
            st.plotly_chart(fig_prob_visitas(filas, H), width="stretch", config=CONFIG_GRAF)
            st.caption("Cada punto es la estimación hecha con los datos disponibles hasta esa visita.")

    formulario(pid)
    c1, c2 = st.columns(2)
    if len(p["visitas"]) > 1:
        ultima = motor.ordenar(p["visitas"])[-1]
        with c1.popover("Borrar la última visita"):
            st.markdown(f"Se borrará la visita del {mes_txt(ultima['mes'])} de esta sesión. "
                        "No se puede deshacer.")
            if st.button(f"Borrar la visita del {mes_txt(ultima['mes'])}", key=f"borrar_{pid}",
                         type="primary"):
                p["visitas"] = motor.ordenar(p["visitas"])[:-1]
                st.rerun()
    if f["pred"] is not None:
        c2.download_button("Descargar informe (HTML)", data=informe_html(p, filas, i, H),
                           file_name="informe_primer_evento_ela.html", mime="text/html", key=f"inf_{pid}")


# --------------------------------------------------------------------------- #
# Vista Paciente y familia
# --------------------------------------------------------------------------- #
def vista_familia(pid):
    p = st.session_state.pacientes[pid]
    filas = calcular(p)
    ult = filas[-1]
    st.header(p["alias"], anchor=False)
    if not ult["elegible"]:
        st.info("En la última visita ya consta una ayuda para alimentarse o para respirar. Esta "
                "herramienta solo estima qué se registra primero, así que ya no se calcula. Vuestro "
                "equipo os acompañará en los siguientes pasos.")
    elif ult["error"]:
        st.info("Faltan datos para calcular la estimación de la última visita. Podéis completarlos "
                "con el cuestionario de más abajo o con vuestro equipo.")
    else:
        h = st.segmented_control("En los próximos", [3, 6, 12], default=6, key=f"hfam_{pid}",
                                 format_func=lambda m: f"{m} meses") or 6
        rep = motor.reparto_100(ult["pred"]["horizontes"][h])
        st.markdown(f"<p class='entradilla'>De cada <b>100 personas</b> en una situación parecida, "
                    f"en los próximos {h} meses:</p>", unsafe_allow_html=True)
        c1, c2 = st.columns([1, 1.25], gap="large")
        resumen = "; ".join(f"{rep[k]} {FAMILIA[k]}" for k in ORDEN)
        with c1:
            iconos = "".join(persona_svg(COLOR[k]) for k in ORDEN for _ in range(rep[k]))
            st.markdown(f'<div class="pictograma" role="img" aria-label="Pictograma de 100 personas: '
                        f'{e(resumen)}">{iconos}</div>', unsafe_allow_html=True)
        with c2:
            st.markdown('<ul class="familia">' + "".join(
                f'<li><span class="muestra" style="background:{COLOR[k]}"></span>'
                f'<span>unas <b>{rep[k]}</b> {e(FAMILIA[k])}</span></li>' for k in ORDEN) + "</ul>",
                unsafe_allow_html=True)
        st.caption("Es una estimación a partir de personas que participaron en ensayos clínicos, no una "
                   "predicción segura. No dice cuándo conviene una intervención: eso se decide con "
                   "vuestro equipo.")
        if ult["visita"].get("fuente") == "cuestionario":
            st.caption("La última visita procede del cuestionario simplificado.")
    st.subheader("Preguntas que podéis llevar a la consulta", anchor=False)
    st.markdown("""<div class="preguntas">

- ¿Cómo están la deglución y el peso desde la última visita?
- ¿Qué cambios en la respiración conviene comentar con el equipo?
- ¿Qué opciones hay para la alimentación y la respiración, y qué implica cada una?
- ¿Cuándo volveremos a revisar estos datos?
</div>""", unsafe_allow_html=True)
    cuestionario(pid)


PASOS = ["q1", "q2", "q3", "q4", "gastro", "q5", "q6", "q7", "q8", "q9", "q10", "q11", "q12"]


def cuestionario(pid):
    st.divider()
    st.subheader("Cuestionario simplificado, una pregunta cada vez", anchor=False)
    st.caption(NOTA_ESCALA)
    est = st.session_state.setdefault("cuest", {"paso": 0, "resp": {}, "pid": pid})
    if est["pid"] != pid:
        est.update(paso=0, resp={}, pid=pid)
    paso = est["paso"]
    if paso < len(PASOS):
        q = PASOS[paso]
        st.progress(paso / len(PASOS), text=f"Pregunta {paso + 1} de {len(PASOS)}")
        if q == "gastro":
            titulo, ops, vals = "¿Tiene una sonda de gastrostomía?", ["No", "Sí"], [False, True]
            previo = est["resp"].get("q5b")
        else:
            titulo, ops0 = ITEM[q]
            ops, vals = ops0, [4, 3, 2, 1, 0]
            previo = est["resp"].get(q)
            if q == "q5" and est["resp"].get("q5b"):
                titulo += ", con la gastrostomía"
        elegido = st.radio(titulo, list(range(len(ops))), format_func=lambda j: ops[j],
                           index=None if previo is None else vals.index(previo), key=f"cq_{pid}_{q}")
        c1, c2 = st.columns(2)
        if paso > 0 and c1.button("Volver a la anterior", width="stretch", key=f"ant_{pid}"):
            est["paso"] -= 1
            st.rerun()
        if c2.button("Siguiente pregunta", width="stretch", type="primary", disabled=elegido is None,
                     key=f"sig_{pid}"):
            est["resp"]["q5b" if q == "gastro" else q] = vals[elegido]
            est["paso"] += 1
            st.rerun()
        return
    resp = dict(est["resp"])
    sub = motor.subescalas(resp)
    st.success(f"Respuestas completas. Bulbar {sub['bulbar']} de 12, respiratoria {sub['respiratoria']} "
               f"de 8 y motora {sub['motora']} de 20.")
    visita_prueba = {"items": resp}
    motivos = motor.motivos_visita(visita_prueba)
    if motivos:
        st.info("Con estas respuestas ya consta " + "; ".join(motivos) + ". Si la añadís, no se "
                "calculará la estimación desde esta visita.")
    p = st.session_state.pacientes[pid]
    ult = max(v["mes"] for v in p["visitas"])
    c1, c2 = st.columns(2)
    mes = c1.number_input("Meses desde la primera visita", 0.0, 120.0, float(ult) + 1, step=1.0,
                          key=f"cmes_{pid}")
    peso = c2.number_input("Peso de hoy en kg, si lo sabe", 20.0, 300.0, value=None, step=0.5,
                           placeholder="Sin dato", key=f"cpeso_{pid}")
    c1, c2 = st.columns(2)
    if c1.button("Añadir como visita", type="primary", width="stretch", key=f"cadd_{pid}"):
        p["visitas"] = [v for v in p["visitas"] if v["mes"] != mes] + [{
            "mes": float(mes), "fuente": "cuestionario", "items": resp, "fvc": None, "svc": None,
            "peso": peso, "gastrostomia": False, "ventilacion": False}]
        est.update(paso=0, resp={})
        st.rerun()
    if c2.button("Empezar de nuevo", width="stretch", key=f"creset_{pid}"):
        est.update(paso=0, resp={})
        st.rerun()


# --------------------------------------------------------------------------- #
# Sobre el modelo
# --------------------------------------------------------------------------- #
def sobre_el_modelo():
    st.header("Sobre el modelo", anchor=False)
    st.markdown(
        "**Qué estima.** En cada visita de una persona con ELA, la probabilidad de que lo primero que "
        "se registre en los próximos 3, 6 y 12 meses sea una gastrostomía, una ventilación (no invasiva "
        "o invasiva), ambas en la misma visita o el fallecimiento sin ninguna de las dos. La quinta "
        "categoría es no registrar nada. Las cinco son excluyentes y suman 100 %. El horizonte "
        "principal es de 6 meses.\n\n"
        "**Qué no hace.** No establece la fecha óptima de una gastrostomía ni recomienda una "
        "intervención. Estima señales registradas en ensayos clínicos, que también reflejan prácticas "
        "de tratamiento.")
    with st.expander("Las siete entradas"):
        st.markdown(
            "| Dato | Cómo se obtiene |\n|---|---|\n"
            "| Edad | Edad basal en años |\n"
            "| Meses desde los primeros síntomas | Hasta la visita; se suman los meses entre visitas |\n"
            "| Bulbar | Q1 + Q2 + Q3, de 0 a 12 |\n"
            "| Respiratoria | Q10 + Q11 (disnea y ortopnea), de 0 a 8; Q12 se excluye |\n"
            "| Motora | Q4 + Q6 + Q7 + Q8 + Q9, de 0 a 20; Q5 se excluye |\n"
            "| Capacidad vital | FVC más reciente en 90 días; si no hay, SVC de esa ventana |\n"
            "| Cambio de peso | Peso de hasta 60 días frente al primer peso válido; se descarta si supera ±30 % |\n\n"
            "Si falta un ítem, solo queda ausente su subescala. Sexo, tipo de inicio, pendientes, IMC "
            "o fuerza de agarre no son entradas del modelo.")
    with st.expander("Cuándo deja de aplicarse"):
        st.markdown(
            "El modelo solo estima el primer evento. Desde la visita en que consta gastrostomía, "
            "Q3 ≤ 1, Q5 respondido como Q5b, asistencia ventilatoria o Q12 ≤ 3, la app deja de calcular. "
            "Las estimaciones de visitas anteriores se mantienen.")
    with st.expander("Cómo se calcula"):
        st.markdown(
            "XGBoost con siete variables clínicas. Combina riesgos mensuales competitivos durante 12 "
            "meses con los datos de la visita fijos, por lo que el resultado ya es acumulado. Los "
            "datos ausentes se completan con la mediana del entrenamiento y un indicador de ausencia. "
            "Se eligió porque, con la mitad de variables, ofrecía una discriminación similar a la de "
            "alternativas de 14 variables; no se demostró superioridad estadística.")
    with st.expander("Datos y validación"):
        st.markdown(
            "- **Datos:** PRO-ACT, 5.152 personas elegibles, con partición por paciente y sin "
            "validación cruzada. De 3.435 personas de desarrollo, 2.404 se usaron para el ajuste y "
            "1.031 para la validación interna de selección.\n"
            "- **Validación interna de desarrollo a 6 meses:** 4.844 visitas evaluables de 836 "
            "personas.\n\n"
            "| Medida | Valor |\n|---|---|\n"
            "| AUC macro | 0,823 |\n| AUC gastrostomía primero | 0,865 |\n"
            "| AUC ventilación primero | 0,761 |\n| Brier multiclase | 0,343 |\n\n"
            "La AUC mide la capacidad de ordenar a las personas según su riesgo (discriminación), no "
            "el porcentaje de aciertos. Esta misma validación se usó para elegir variables y cortes. "
            "**La validación externa está pendiente.**")
    with st.expander("Etiqueta experimental a 6 meses"):
        st.markdown(
            "Opcional y desactivada por defecto. Compara cada probabilidad a 6 meses con un corte "
            "(gastrostomía 0,315; ventilación 0,220; ambas 0,075; muerte 0,135) optimizado por F1 en la "
            "primera visita de validación. No modifica las probabilidades ni constituye un límite "
            "clínico validado.")
    with st.expander("Limitaciones"):
        st.markdown(
            "- Personas de **ensayos clínicos**, que pueden diferir de las atendidas en consulta.\n"
            "- Gastrostomía y ventilación se deducen del ALSFRS-R (Q3 ≤ 1 o Q5b; Q12 ≤ 3) y se fechan "
            "en la visita en que se detectan; se desconoce la fecha exacta entre visitas.\n"
            "- «Ambas» significa detección en la misma visita, sin conocer el orden real.\n"
            "- El fallecimiento solo cuenta si ocurre hasta 30 días después del último control.\n"
            "- El cuestionario simplificado no es la escala validada.\n"
            "- Hay que recalcular en cada visita con los datos disponibles hasta ese día.")
    with st.expander("Privacidad"):
        st.markdown(
            "La app funciona en local. Lo que se introduce vive solo en la sesión del navegador: no se "
            "guarda en disco ni se envía a servicios externos. Use alias, nunca datos identificativos.")


# --------------------------------------------------------------------------- #
# Informe descargable
# --------------------------------------------------------------------------- #
def informe_html(p, filas, i, H):
    f = filas[i]
    h = f["pred"]["horizontes"]
    barras = "".join(
        f"<div class='fila'><span class='eje'>{m} meses</span>{barra_html(h[m])}</div>" for m in (3, 6, 12))
    tabla = tabla_horizontes(f["pred"])
    cab = "".join(f"<th scope='col'>{e(c)}</th>" for c in tabla.columns)
    cuerpo = "".join(f"<tr><th scope='row'>{e(idx)}</th>" + "".join(f"<td>{e(v)}</td>" for v in fila)
                     + "</tr>" for idx, fila in zip(tabla.index, tabla.values))
    datos = tabla_datos(filas, i)
    dcab = "".join(f"<th scope='col'>{e(c)}</th>" for c in ["Dato", *datos.columns])
    dcuerpo = "".join(f"<tr><th scope='row'>{e(idx)}</th>" + "".join(f"<td>{e(v)}</td>" for v in fila)
                      + "</tr>" for idx, fila in zip(datos.index, datos.values))
    leyenda = "".join(f"<li><span class='muestra' style='background:{COLOR[k]}'></span>{e(NOMBRE[k])}</li>"
                      for k in ORDEN)
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Informe del primer evento registrado · ELA</title>
<style>
body {{ font-family: {FUENTE}; color: {TINTA}; background: #FFFFFF; max-width: 860px; margin: 0 auto;
       padding: 1.5rem; line-height: 1.5; font-size: 17px; }}
h1 {{ font-size: 1.7rem; margin-bottom: 0.2rem; }} h2 {{ font-size: 1.2rem; margin-top: 2rem; }}
.meta {{ color: {TINTA_2}; }}
table {{ border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }}
th, td {{ border-bottom: 1px solid {LINEA}; padding: 0.45rem 0.6rem; text-align: left; vertical-align: top; }}
thead th {{ border-bottom: 2px solid {TINTA}; }}
.fila {{ display: grid; grid-template-columns: 5.5rem 1fr; align-items: center; gap: 0.6rem; }}
.barra {{ display: flex; height: 1.6rem; border: 1px solid {LINEA}; border-radius: 4px; overflow: hidden;
          background: {COLOR['sin_evento']}; margin: 0.25rem 0; }}
.barra span {{ display: block; height: 100%; }}
.barra span {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
ul.ley {{ list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: 0.4rem 1.2rem; }}
.muestra {{ display: inline-block; width: 0.8rem; height: 0.8rem; border-radius: 2px; margin-right: 0.35rem;
            vertical-align: -1px; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.aviso {{ margin-top: 2rem; padding-top: 0.8rem; border-top: 2px solid {TINTA}; color: {TINTA_2}; font-size: 0.95rem; }}
</style></head><body>
<h1>Informe del primer evento registrado</h1>
<p class="meta">{e(p['alias'])}. Estimación desde la visita del {e(mes_txt(f['mes']))}.
Generado el {date.today().strftime('%d/%m/%Y')} en una sesión local; no se ha guardado en ningún servidor.</p>
<h2>Qué se registrará primero</h2>
{barras}
<ul class="ley">{leyenda}</ul>
<table><thead><tr><th scope="col">Categoría</th>{cab}</tr></thead><tbody>{cuerpo}</tbody></table>
<p class="meta">Las cinco categorías son excluyentes y suman 100 %. El resumen de ventilación suma
«ventilación primero» y «ambas en la misma visita»; «ambas» no indica el orden real.</p>
<h2>Datos utilizados</h2>
<table><thead><tr>{dcab}</tr></thead><tbody>{dcuerpo}</tbody></table>
<p class="meta">Los datos y sus cambios describen la evolución; no explican la estimación ni indican causalidad.</p>
<p class="aviso">{e(LIMITE)} Horizonte principal: 6 meses. Validación interna de desarrollo a 6 meses:
AUC macro 0,823 (discriminación, no porcentaje de aciertos). Validación externa pendiente.</p>
</body></html>"""


# --------------------------------------------------------------------------- #
def main():
    st.set_page_config(page_title="ELA · Qué se registrará primero", layout="wide",
                       initial_sidebar_state="auto")
    estilo()
    if "pacientes" not in st.session_state:
        st.session_state.pacientes = copy.deepcopy(ejemplos.EJEMPLOS)
    if "ir_a" in st.session_state:
        st.session_state.sel = st.session_state.pop("ir_a")
    if st.session_state.get("sel") not in st.session_state.pacientes:
        st.session_state.sel = "REF"
    pacientes = st.session_state.pacientes

    with st.sidebar:
        st.selectbox("Persona", list(pacientes), key="sel", format_func=lambda k: pacientes[k]["alias"])
        H = st.segmented_control("Horizonte", [3, 6, 12], default=6, key="H",
                                 format_func=lambda m: f"{m} meses") or 6
        st.caption("El horizonte principal es de 6 meses.")
        etiqueta = st.toggle("Mostrar la etiqueta experimental a 6 meses", key="etq")
        st.divider()
        st.caption("Lo que introduzca vive solo en esta sesión: no se guarda ni se envía. Use alias.")

    st.title("Qué se registrará primero", anchor=False)
    st.markdown("<p class='entradilla'>Estimación, en cada visita de una persona con ELA, de si lo primero "
                "que se registrará en los próximos meses será una gastrostomía, una ventilación, ambas o "
                "ninguna. Sirve para preparar la conversación sobre nutrición y respiración.</p>",
                unsafe_allow_html=True)

    tab_n, tab_p, tab_s = st.tabs(["Neurólogo", "Paciente y familia", "Sobre el modelo"])
    with tab_n:
        panel(H)
        formulario()
        ficha(st.session_state.sel, H, etiqueta)
    with tab_p:
        vista_familia(st.session_state.sel)
    with tab_s:
        sobre_el_modelo()
    st.caption(LIMITE)


main()

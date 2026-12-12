"""
app.py — ¿Respiración o nutrición primero? Apoyo a la decisión compartida en ELA.

Arranque (desde la raíz del repo):
    cd modelo_FINAL && ../.venv/bin/streamlit run app/app.py

Usa SOLO results/modelo_coeficientes.json y resultados agregados de results/ y docs/.
Nunca lee datos de pacientes ni data/processed/. Lo que se introduce vive solo en la sesión.
"""
import copy
import html
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import motor  # noqa: E402

MODELO_DIR = AQUI.parent
RES = MODELO_DIR / "results"
DOCS = MODELO_DIR / "docs"

AZUL, VERDE, FONDO = "#1E3A8A", "#10B981", "#F8FAFC"
AMARILLO, ROJO, GRIS = "#F59E0B", "#DC2626", "#64748B"
COLOR_CAT = {"solo_gastrostomia": "#0E9F6E", "solo_vni": AZUL, "ambos": "#7C3AED", "muerte": GRIS}
NOMBRE_CAT = {"solo_gastrostomia": "Solo gastrostomía", "solo_vni": "Solo VNI",
              "ambos": "Ambas a la vez", "muerte": "Muerte sin evento previo",
              "respiracion_antes_o_a_la_vez": "Respiración antes o a la vez"}
NOTA_ESCALA = "Redacción simplificada de la escala ALSFRS-R; no es la versión validada."
PIE = ("Modelo entrenado con pacientes de ensayos clínicos (PRO-ACT), con validación solo interna. "
       "Es un apoyo a la decisión compartida: no sustituye el criterio clínico.")

# --------------------------------------------------------------------------- #
# Pacientes de ejemplo (INVENTADOS)
# --------------------------------------------------------------------------- #
EJEMPLOS = {
    "A": {"nombre": "Ejemplo A · inicio bulbar, progresión rápida", "edad": 67, "sexo_mujer": 1,
          "inicio_bulbar": "bulbar", "meses_inicio_primera": 9, "autoinformado": False,
          "visitas": [
              {"mes": 0, "bulbar": 9, "respiratoria": 12, "total": 38, "vc": 86, "vc_tipo": "FVC", "peso": 63},
              {"mes": 2, "bulbar": 8, "respiratoria": 12, "total": 35, "vc": 83, "vc_tipo": "FVC", "peso": 61},
              {"mes": 4, "bulbar": 7, "respiratoria": 11, "total": 31, "vc": 79, "vc_tipo": "FVC", "peso": 58.5}]},
    "B": {"nombre": "Ejemplo B · inicio espinal, capacidad vital en descenso, bulbar conservada",
          "edad": 58, "sexo_mujer": 0, "inicio_bulbar": "no_bulbar", "meses_inicio_primera": 16,
          "autoinformado": False,
          "visitas": [
              {"mes": 0, "bulbar": 12, "respiratoria": 11, "total": 37, "vc": 76, "vc_tipo": "FVC", "peso": 82},
              {"mes": 3, "bulbar": 12, "respiratoria": 10, "total": 33, "vc": 65, "vc_tipo": "FVC", "peso": 81},
              {"mes": 6, "bulbar": 11, "respiratoria": 9, "total": 29, "vc": 54, "vc_tipo": "FVC", "peso": 79}]},
    "C": {"nombre": "Ejemplo C · progresión lenta", "edad": 49, "sexo_mujer": 1,
          "inicio_bulbar": "no_bulbar", "meses_inicio_primera": 40, "autoinformado": False,
          "visitas": [
              {"mes": 0, "bulbar": 12, "respiratoria": 12, "total": 42, "vc": 98, "vc_tipo": "FVC", "peso": 64},
              {"mes": 4, "bulbar": 12, "respiratoria": 12, "total": 41, "vc": 96, "vc_tipo": "FVC", "peso": 64}]},
    "D": {"nombre": "Ejemplo D · inicio espinal, mayor, capacidad vital baja", "edad": 72,
          "sexo_mujer": 0, "inicio_bulbar": "no_bulbar", "meses_inicio_primera": 22,
          "autoinformado": False,
          "visitas": [
              {"mes": 0, "bulbar": 11, "respiratoria": 11, "total": 33, "vc": 66, "vc_tipo": "SVC", "peso": 75},
              {"mes": 2, "bulbar": 10, "respiratoria": 10, "total": 30, "vc": 60, "vc_tipo": "SVC", "peso": 73}]},
    "E": {"nombre": "Ejemplo E · sin fecha de inicio de síntomas", "edad": 61, "sexo_mujer": 1,
          "inicio_bulbar": "desconocido", "meses_inicio_primera": None, "autoinformado": False,
          "visitas": [
              {"mes": 0, "bulbar": 11, "respiratoria": 11, "total": 36, "vc": None, "vc_tipo": None, "peso": 58}]},
}

ITEMS = [  # ALSFRS-R, redacción breve (4 = normal ... 0 = máxima afectación)
    ("q1", "Habla", ["Normal", "Alteraciones que se notan", "Se me entiende si repito",
                     "Necesito apoyarme en otras formas de comunicarme", "He perdido el habla útil"]),
    ("q2", "Saliva", ["Normal", "Algo más de saliva; puedo babear por la noche",
                      "Bastante saliva; babeo un poco", "Mucha saliva; babeo a veces",
                      "Babeo mucho; necesito un pañuelo siempre"]),
    ("q3", "Tragar", ["Normal", "A veces me atraganto", "He cambiado la textura de la comida",
                      "Necesito alimentación por sonda como complemento",
                      "No como nada por boca (solo por sonda)"]),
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
    ("q12", "Ayuda para respirar (ventilación)", ["No uso", "Uso a ratos (BiPAP)",
                                                  "Uso continuo por la noche", "Uso continuo día y noche",
                                                  "Ventilación invasiva (traqueostomía)"]),
]


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #
@st.cache_data
def modelo_json():
    return motor.cargar_modelo()


def estilo():
    st.markdown(f"""
<style>
html, body, [class*="css"] {{ font-size: 18px; }}
.block-container {{ padding-top: 1.5rem; padding-bottom: 6rem; max-width: 1200px; }}
h1, h2, h3 {{ color: {AZUL}; }}
.stButton button, .stDownloadButton button, .stFormSubmitButton button {{
    font-size: 1.05rem; min-height: 3rem; border-radius: 10px; }}
div[role="radiogroup"] label {{ font-size: 1.1rem; padding: 0.45rem 0.3rem; }}
.tarjeta {{ background: white; border: 1px solid #CBD5E1; border-radius: 14px; padding: 0.9rem 1rem;
           margin-bottom: 0.4rem; }}
.tarjeta .pct {{ font-size: 2rem; font-weight: 700; color: {AZUL}; }}
.punto {{ display: inline-block; width: 1.1rem; height: 1.1rem; border-radius: 50%;
          vertical-align: middle; margin-right: 0.4rem; }}
.grande {{ font-size: 1.45rem; line-height: 1.5; }}
.mensaje {{ border-left: 8px solid {AZUL}; background: white; padding: 1rem 1.2rem; border-radius: 8px;
            font-size: 1.25rem; margin: 0.8rem 0; }}
.pie {{ position: fixed; bottom: 0; left: 0; right: 0; background: {AZUL}; color: white;
        padding: 0.45rem 1rem; font-size: 0.85rem; text-align: center; z-index: 1000; }}
.pictograma {{ display: grid; grid-template-columns: repeat(10, 1fr); gap: 4px; max-width: 420px; }}
.pictograma svg {{ width: 100%; height: auto; }}
@media (max-width: 640px) {{ .grande {{ font-size: 1.2rem; }} .tarjeta .pct {{ font-size: 1.6rem; }} }}
</style>
<div class="pie">{html.escape(PIE)}</div>
""", unsafe_allow_html=True)


def calcular(paciente):
    """Variables, incidencias y avisos para cada visita del paciente."""
    modelo = modelo_json()
    xs = motor.variables_por_visita(paciente)
    vis = sorted(paciente["visitas"], key=lambda v: v["mes"])
    out = []
    for x, v in zip(xs, vis):
        cif = motor.incidencia_acumulada(x, modelo)
        out.append({"x": x, "visita": v, "cif": cif, "riesgos": motor.resumen_riesgos(cif),
                    "no_aplica": motor.no_aplica(v), "fuera": motor.fuera_de_rango(x, modelo),
                    "avisos": motor.avisos_aplicables(x, modelo)})
    return out


def semaforo(p, bajo, alto):
    if p < bajo:
        return VERDE, "verde", "bajo"
    if p < alto:
        return AMARILLO, "amarillo", "intermedio"
    return ROJO, "rojo", "alto"


def pct(p):
    return f"{100 * p:.0f} %"


def seccion_md(ruta, prefijo):
    """Devuelve la sección de un .md agregado que empieza por '## {prefijo}'."""
    if not ruta.exists():
        return f"_(No se encuentra {ruta.name})_"
    txt = ruta.read_text(encoding="utf-8")
    m = re.search(rf"^## {re.escape(prefijo)}.*?$(.*?)(?=^## |\Z)", txt, flags=re.S | re.M)
    return m.group(1).strip() if m else f"_(Sección «{prefijo}» no encontrada en {ruta.name})_"


def imagen(nombre, pie=None):
    ruta = RES / nombre
    if ruta.exists():
        st.image(str(ruta), caption=pie, width="stretch")


# --------------------------------------------------------------------------- #
# Gráficos
# --------------------------------------------------------------------------- #
def fig_cif(cif):
    meses = np.arange(0, 13)
    fig = go.Figure()
    for j, cat in enumerate(motor.CATEGORIAS):
        if j == 0:
            continue
        y = np.concatenate([[0], cif[:, j]]) * 100
        fig.add_trace(go.Scatter(x=meses, y=y, mode="lines+markers", name=NOMBRE_CAT[cat],
                                 line=dict(color=COLOR_CAT[cat], width=3),
                                 hovertemplate="%{y:.1f} % a los %{x} meses"))
    yr = np.concatenate([[0], cif[:, 2] + cif[:, 3]]) * 100
    fig.add_trace(go.Scatter(x=meses, y=yr, mode="lines", name=NOMBRE_CAT["respiracion_antes_o_a_la_vez"],
                             line=dict(color=AZUL, width=2, dash="dot"),
                             hovertemplate="%{y:.1f} % a los %{x} meses"))
    fig.update_layout(template="simple_white", height=380, margin=dict(l=10, r=10, t=30, b=10),
                      xaxis_title="Meses desde esta visita", yaxis_title="Incidencia acumulada (%)",
                      legend=dict(orientation="h", y=-0.25), font=dict(size=15),
                      paper_bgcolor=FONDO, plot_bgcolor=FONDO)
    fig.update_xaxes(dtick=3)
    return fig


def fig_contribuciones(contrib):
    if not contrib:
        return None
    items = sorted(contrib.items(), key=lambda kv: kv[1])
    nombres = [motor.NOMBRES.get(k, k.replace("_ausente", "") + " (dato ausente)")
               if not k.endswith("_ausente") else
               motor.NOMBRES.get(k[:-8], k[:-8]) + " (dato ausente)" for k, _ in items]
    vals = [v for _, v in items]
    fig = go.Figure(go.Bar(x=vals, y=nombres, orientation="h",
                           marker_color=[ROJO if v > 0 else VERDE for v in vals],
                           customdata=np.exp(vals),
                           hovertemplate="%{y}: multiplica las odds por %{customdata:.2f}<extra></extra>"))
    fig.update_layout(template="simple_white", height=60 + 34 * len(items),
                      margin=dict(l=10, r=10, t=10, b=10), font=dict(size=14),
                      xaxis_title="← baja el riesgo · sube el riesgo → (log-odds mensual vs referencia)",
                      paper_bgcolor=FONDO, plot_bgcolor=FONDO)
    fig.add_vline(x=0, line_color=GRIS)
    return fig


def fig_evolucion(calc):
    meses = [c["visita"]["mes"] for c in calc]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.12,
                        subplot_titles=("Datos de cada visita", "Predicción a 12 meses en cada visita"),
                        specs=[[{"secondary_y": True}], [{}]])
    fig.add_trace(go.Scatter(x=meses, y=[c["visita"].get("bulbar") for c in calc], name="Bulbar (0-12)",
                             mode="lines+markers", line=dict(color="#0E9F6E", width=3)), row=1, col=1)
    fig.add_trace(go.Scatter(x=meses, y=[c["visita"].get("respiratoria") for c in calc],
                             name="Respiratoria (0-12)", mode="lines+markers",
                             line=dict(color=AZUL, width=3)), row=1, col=1)
    fig.add_trace(go.Scatter(x=meses, y=[c["visita"].get("vc") for c in calc], name="Capacidad vital (%)",
                             mode="lines+markers", line=dict(color=GRIS, width=2, dash="dash")),
                  row=1, col=1, secondary_y=True)
    for clave, color in [("respiracion_antes_o_a_la_vez", AZUL), ("solo_gastrostomia", "#0E9F6E"),
                         ("muerte", GRIS)]:
        fig.add_trace(go.Scatter(x=meses, y=[100 * c["riesgos"][12][clave] for c in calc],
                                 name=f"P({NOMBRE_CAT[clave].lower()}) 12 m", mode="lines+markers",
                                 line=dict(color=color, width=3 if clave != "muerte" else 1.5)),
                      row=2, col=1)
    fig.update_yaxes(title_text="Puntos", range=[0, 12.5], row=1, col=1, secondary_y=False)
    fig.update_yaxes(title_text="CV %", range=[0, 130], row=1, col=1, secondary_y=True)
    fig.update_yaxes(title_text="%", rangemode="tozero", row=2, col=1)
    fig.update_xaxes(title_text="Meses desde la primera visita", row=2, col=1)
    fig.update_layout(template="simple_white", height=560, margin=dict(l=10, r=10, t=40, b=10),
                      legend=dict(orientation="h", y=-0.15), font=dict(size=14),
                      paper_bgcolor=FONDO, plot_bgcolor=FONDO)
    return fig


def persona_svg(color):
    return (f'<svg viewBox="0 0 24 40" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
            f'<circle cx="12" cy="6" r="5" fill="{color}"/>'
            f'<path d="M4 15 Q4 12 7 12 H17 Q20 12 20 15 V26 H17 V39 H13 V27 H11 V39 H7 V26 H4 Z" '
            f'fill="{color}"/></svg>')


def reparto_100(probs):
    """Redondeo a 100 personas por el método del resto mayor."""
    crudo = {k: 100 * v for k, v in probs.items()}
    base = {k: int(np.floor(v)) for k, v in crudo.items()}
    falta = 100 - sum(base.values())
    for k in sorted(crudo, key=lambda k: crudo[k] - base[k], reverse=True)[:falta]:
        base[k] += 1
    return base


# --------------------------------------------------------------------------- #
# Vistas
# --------------------------------------------------------------------------- #
def avisos_visita(c, paciente, nivel="neurologo"):
    if c["no_aplica"]:
        st.error("**El modelo no aplica a esta visita:** " + "; ".join(c["no_aplica"]) +
                 ". Está pensado para personas que todavía no han recibido gastrostomía ni VNI.")
        return False
    if c["visita"].get("autoinformado") or paciente.get("autoinformado"):
        st.info("Las respuestas autoinformadas pueden diferir de las del equipo clínico. El modelo "
                "se entrenó con el ALSFRS-R administrado por evaluadores en ensayos clínicos.")
    for a in c["avisos"]:
        st.warning(a["mensaje"])
    if c["fuera"] and nivel == "neurologo":
        st.warning("**Valores fuera del rango habitual del entrenamiento** (percentiles 1-99); la "
                   "predicción es menos fiable: " + "; ".join(
                       f"{motor.NOMBRES.get(v, v)} = {val:.2f} (rango {lo:.2f} a {hi:.2f})"
                       for v, val, lo, hi in c["fuera"]))
    return True


def panel(pacientes, bajo, alto, H):
    st.subheader("Panel de pacientes")
    st.caption(f"Semáforo según P(respiración antes o a la vez que la nutrición) a {H} meses: "
               f"verde < {bajo} %, amarillo {bajo}-{alto} %, rojo >= {alto} %. Pacientes inventados.")
    ids = list(pacientes)
    for i in range(0, len(ids), 3):
        cols = st.columns(3)
        for col, pid in zip(cols, ids[i:i + 3]):
            p = pacientes[pid]
            calc = calcular(p)
            ult = calc[-1]
            with col:
                if ult["no_aplica"]:
                    color, txt, valor = GRIS, "no aplica", "—"
                else:
                    pr = ult["riesgos"][H]["respiracion_antes_o_a_la_vez"]
                    color, txt, _ = semaforo(100 * pr, bajo, alto)
                    valor = pct(pr)
                st.markdown(
                    f'<div class="tarjeta"><span class="punto" style="background:{color}"></span>'
                    f'<b>{html.escape(p["nombre"])}</b><br><span class="pct">{valor}</span> '
                    f'<span style="color:{GRIS}">respiración antes o a la vez · {txt}</span><br>'
                    f'<small>{len(p["visitas"])} visita(s) · última: mes {ult["visita"]["mes"]}</small>'
                    f'</div>', unsafe_allow_html=True)
                if st.button("Abrir ficha", key=f"abrir_{pid}", width="stretch",
                             type="primary" if st.session_state.sel == pid else "secondary"):
                    st.session_state.sel = pid
                    st.rerun()


def ficha(pid, bajo, alto, H):
    p = st.session_state.pacientes[pid]
    calc = calcular(p)
    c = calc[-1]
    st.divider()
    st.subheader(f"Ficha: {p['nombre']}")
    inicio = {"bulbar": "bulbar", "no_bulbar": "no bulbar (espinal u otro)", "desconocido": "desconocido"}
    st.caption(f"{p['edad'] if p['edad'] is not None else '¿?'} años · "
               f"{'mujer' if p['sexo_mujer'] == 1 else 'hombre' if p['sexo_mujer'] == 0 else 'sexo no indicado'}"
               f" · inicio {inicio[p['inicio_bulbar']]} · predicción desde la visita del mes "
               f"{c['visita']['mes']}")
    if avisos_visita(c, p):
        r = c["riesgos"]
        pr = r[H]["respiracion_antes_o_a_la_vez"]
        color, txt, _ = semaforo(100 * pr, bajo, alto)
        st.markdown(f'<div class="mensaje" style="border-left-color:{color}">'
                    f'<b>P(respiración antes o a la vez que la nutrición) a {H} meses: {pct(pr)}</b> '
                    f'— semáforo {txt}. Equivale a solo VNI + ambas en el mismo intervalo.</div>',
                    unsafe_allow_html=True)
        cols = st.columns(4)
        for col, cat in zip(cols, ["solo_gastrostomia", "solo_vni", "ambos", "muerte"]):
            col.metric(f"{NOMBRE_CAT[cat]} · {H} m", pct(r[H][cat]))
        st.plotly_chart(fig_cif(c["cif"]), width="stretch", config={"displaylogo": False})
        tabla = pd.DataFrame({f"{h} meses": {NOMBRE_CAT[k]: pct(r[h][k]) for k in
                                             ["solo_gastrostomia", "solo_vni", "ambos", "muerte",
                                              "respiracion_antes_o_a_la_vez"]} for h in (3, 6, 12)})
        st.dataframe(tabla, width="stretch")

        st.markdown("**¿Qué empuja el riesgo?** Contribución de cada variable frente a un paciente de "
                    "referencia (valores medianos del entrenamiento, inicio no bulbar, FVC, sin datos "
                    "ausentes). Rojo = sube el riesgo; verde = lo baja.")
        causa = st.radio("Desenlace", ["solo_vni", "solo_gastrostomia", "ambos", "muerte"],
                         format_func=lambda k: NOMBRE_CAT[k], horizontal=True, key=f"causa_{pid}")
        fc = fig_contribuciones(motor.contribuciones(c["x"], modelo_json(), causa))
        if fc is None:
            st.caption("Este paciente coincide con el de referencia.")
        else:
            st.plotly_chart(fc, width="stretch", config={"displaylogo": False})

    txt = evento_siguiente_md(p["inicio_bulbar"])
    if txt:
        with st.expander("¿Y después del primer tratamiento? (descriptivo)"):
            st.markdown(txt)
    st.markdown("**Evolución** (los datos de cada visita y cómo se actualiza la predicción)")
    st.plotly_chart(fig_evolucion(calc), width="stretch", config={"displaylogo": False})
    with st.expander("Valores calculados en la última visita"):
        x = c["x"]
        st.write({motor.NOMBRES.get(k, k): (None if v is None else (round(v, 3) if isinstance(v, float) else v))
                  for k, v in x.items() if k != "mes"})

    formulario_visita(pid)
    col1, col2 = st.columns(2)
    if len(p["visitas"]) > 1 and col1.button("Borrar la última visita", key=f"borrar_v_{pid}"):
        p["visitas"] = sorted(p["visitas"], key=lambda v: v["mes"])[:-1]
        st.rerun()
    if not c["no_aplica"]:
        col2.download_button("Descargar informe (HTML)", data=informe_html(p, c),
                             file_name="informe_ela_prediccion.html", mime="text/html",
                             key=f"inf_{pid}")


def formulario_visita(pid, nuevo=False):
    p = None if nuevo else st.session_state.pacientes[pid]
    titulo = "Nuevo paciente (primera visita)" if nuevo else "Añadir una visita a este paciente"
    with st.expander(titulo):
        modo = st.radio("Introducir", ["Subescalas y total", "Los 12 ítems del ALSFRS-R"], horizontal=True,
                        key=f"modo_{pid}_{nuevo}")
        with st.form(f"form_{pid}_{nuevo}"):
            if nuevo:
                nombre = st.text_input("Nombre o alias (no use datos identificativos reales)", "Paciente nuevo")
                c1, c2, c3 = st.columns(3)
                edad = c1.number_input("Edad", 18, 100, 60)
                sexo = c2.selectbox("Sexo", ["mujer", "hombre", "no indicado"])
                inicio = c3.selectbox("Sitio de inicio", ["no_bulbar", "bulbar", "desconocido"],
                                      format_func=lambda k: {"bulbar": "bulbar", "no_bulbar": "espinal u otro",
                                                             "desconocido": "desconocido"}[k])
                c1, c2 = st.columns(2)
                sin_inicio = c2.checkbox("Fecha de inicio de síntomas desconocida")
                m_ini = c1.number_input("Meses desde el inicio de síntomas (hoy)", 0.0, 240.0, 18.0, step=1.0)
                mes = 0.0
            else:
                ult = max(v["mes"] for v in p["visitas"])
                mes = st.number_input("Meses desde la primera visita", 0.0, 120.0, float(ult) + 3, step=1.0)
            items = {}
            if modo == "Subescalas y total":
                c1, c2, c3 = st.columns(3)
                bulbar = c1.number_input("Bulbar (Q1+Q2+Q3, 0-12)", 0, 12, 11)
                resp = c2.number_input("Respiratoria (R1+R2+R3, 0-12)", 0, 12, 12)
                total = c3.number_input("ALSFRS-R total (0-48)", 0, 48, 38)
                c1, c2 = st.columns(2)
                gastro = c1.checkbox("Ya tiene gastrostomía")
                vni = c2.checkbox("Ya usa VNI")
            else:
                st.caption(NOTA_ESCALA)
                cols = st.columns(3)
                for k, (q, txt, ops) in enumerate(ITEMS):
                    items[q] = 4 - cols[k % 3].selectbox(f"{q.upper()} · {txt}", list(range(5)),
                                                          format_func=lambda i, o=ops: f"{4 - i} · {o[i]}",
                                                          key=f"{pid}_{nuevo}_{q}")
                gastro = st.checkbox("Ya tiene gastrostomía (Q5b en lugar de Q5a)")
                vni = False
                bulbar, resp, total = motor.subescalas_desde_items(items)
            c1, c2, c3 = st.columns(3)
            vc_on = c1.checkbox("Hay capacidad vital de hoy", value=True)
            vc = c2.number_input("Capacidad vital (% del previsto)", 5.0, 200.0, 80.0)
            vc_tipo = c3.selectbox("Medida", ["FVC", "SVC"])
            c1, c2 = st.columns(2)
            peso_on = c1.checkbox("Hay peso de hoy", value=True)
            peso = c2.number_input("Peso (kg)", 25.0, 250.0, 70.0)
            if nuevo:
                st.caption("Para el % de cambio de peso se usa el peso de la primera visita; añada "
                           "visitas posteriores para calcular pendientes y cambio de peso.")
            ok = st.form_submit_button("Guardar en la sesión", type="primary")
        if ok:
            visita = {"mes": float(mes), "bulbar": bulbar, "respiratoria": resp, "total": total,
                      "vc": float(vc) if vc_on else None, "vc_tipo": vc_tipo if vc_on else None,
                      "peso": float(peso) if peso_on else None, "items": items or None,
                      "gastrostomia": gastro, "vni": vni}
            if nuevo:
                nid = f"N{len(st.session_state.pacientes) + 1}"
                st.session_state.pacientes[nid] = {
                    "nombre": nombre, "edad": edad,
                    "sexo_mujer": {"mujer": 1, "hombre": 0}.get(sexo), "inicio_bulbar": inicio,
                    "meses_inicio_primera": None if sin_inicio else float(m_ini),
                    "autoinformado": False, "visitas": [visita]}
                st.session_state.sel = nid
            else:
                p["visitas"] = [v for v in p["visitas"] if v["mes"] != visita["mes"]] + [visita]
            st.rerun()


def vista_paciente(pid, bajo, alto):
    p = st.session_state.pacientes[pid]
    calc = calcular(p)
    c = calc[-1]
    st.markdown(f"### {html.escape(p['nombre'])}")
    if not avisos_visita(c, p, nivel="paciente"):
        st.markdown('<div class="mensaje">Esta herramienta está pensada para personas que todavía '
                    'no usan gastrostomía ni ayuda para respirar. Su equipo le acompañará con los '
                    'siguientes pasos.</div>', unsafe_allow_html=True)
    else:
        r = c["riesgos"][12]
        reparto = reparto_100({"resp": r["respiracion_antes_o_a_la_vez"], "gastro": r["solo_gastrostomia"],
                               "muerte": r["muerte"], "ninguno": r["sin_evento"]})
        st.markdown(f'<p class="grande">De cada <b>100 personas</b> en una situación parecida, en el '
                    f'próximo año:</p>', unsafe_allow_html=True)
        leyenda = [("resp", AZUL, "necesitarán ayuda para respirar (VNI) antes o a la vez que ayuda "
                                  "para alimentarse"),
                   ("gastro", "#0E9F6E", "necesitarán primero ayuda para alimentarse (gastrostomía)"),
                   ("muerte", GRIS, "fallecerán sin haber necesitado antes ninguna de las dos"),
                   ("ninguno", "#CBD5E1", "no necesitarán ninguna de las dos en este año")]
        col1, col2 = st.columns([1, 1])
        with col1:
            iconos = "".join(persona_svg(color) for k, color, _ in leyenda for _ in range(reparto[k]))
            st.markdown(f'<div class="pictograma" role="img" aria-label="Pictograma de 100 personas">'
                        f'{iconos}</div>', unsafe_allow_html=True)
        with col2:
            for k, color, texto in leyenda:
                st.markdown(f'<p class="grande"><span class="punto" style="background:{color}"></span>'
                            f'unas <b>{reparto[k]}</b> {texto}</p>', unsafe_allow_html=True)
        pr = 100 * r["respiracion_antes_o_a_la_vez"]
        if pr >= alto:
            msg = ("<b>Conviene hablar pronto con el equipo sobre la gastrostomía.</b> En personas en "
                   "una situación parecida, la respiración puede verse afectada antes o a la vez que la "
                   "alimentación, y por eso suele aconsejarse plantear la gastrostomía con tiempo.")
        elif pr >= bajo:
            msg = ("Puede ser un buen momento para <b>preguntar al equipo</b> por la gastrostomía y la "
                   "ayuda para respirar, y para ir pensando en sus preferencias.")
        else:
            msg = ("Por ahora la probabilidad es <b>baja</b>. El equipo lo seguirá revisando en cada "
                   "visita.")
        st.markdown(f'<div class="mensaje">{msg}</div>', unsafe_allow_html=True)
        st.caption("Es una estimación a partir de personas parecidas que participaron en ensayos "
                   "clínicos, no una predicción segura sobre usted. Las decisiones se toman con su "
                   "equipo.")
    cuestionario(pid)


def cuestionario(pid):
    st.divider()
    st.markdown("### Responder el cuestionario (una pregunta cada vez)")
    st.info("Las respuestas autoinformadas pueden diferir de las del equipo clínico: el modelo se "
            "entrenó con el ALSFRS-R administrado por evaluadores en ensayos clínicos.")
    st.caption(NOTA_ESCALA)
    est = st.session_state.setdefault("cuest", {"paso": 0, "resp": {}, "pid": pid})
    if est["pid"] != pid:
        est.update(paso=0, resp={}, pid=pid)
    paso = est["paso"]
    if paso < len(ITEMS):
        q, txt, ops = ITEMS[paso]
        st.progress(paso / len(ITEMS), text=f"Pregunta {paso + 1} de {len(ITEMS)}")
        st.markdown(f'<p class="grande"><b>{txt}</b></p>', unsafe_allow_html=True)
        previo = est["resp"].get(q)
        elegido = st.radio(txt, list(range(5)), index=None if previo is None else 4 - previo,
                           format_func=lambda i: ops[i], key=f"cq_{pid}_{q}", label_visibility="collapsed")
        c1, c2 = st.columns(2)
        if paso > 0 and c1.button("← Anterior", width="stretch", key=f"ant_{pid}"):
            est["paso"] -= 1
            st.rerun()
        if c2.button("Siguiente →", width="stretch", type="primary", disabled=elegido is None,
                     key=f"sig_{pid}"):
            est["resp"][q] = 4 - elegido
            est["paso"] += 1
            st.rerun()
    else:
        b, rr, t = motor.subescalas_desde_items(est["resp"])
        st.success(f"Resultado: bulbar {b}/12 · respiratoria {rr}/12 · total {t}/48")
        p = st.session_state.pacientes[pid]
        ult = max(v["mes"] for v in p["visitas"])
        c1, c2 = st.columns(2)
        mes = c1.number_input("Meses desde la primera visita", 0.0, 120.0, float(ult) + 1, step=1.0,
                              key=f"cmes_{pid}")
        peso = c2.number_input("Peso de hoy en kg (0 si no lo sabe)", 0.0, 250.0, 0.0, key=f"cpeso_{pid}")
        c1, c2 = st.columns(2)
        if c1.button("Añadir como nueva visita", type="primary", width="stretch", key=f"cadd_{pid}"):
            p["visitas"] = [v for v in p["visitas"] if v["mes"] != mes] + [{
                "mes": float(mes), "bulbar": b, "respiratoria": rr, "total": t, "vc": None,
                "vc_tipo": None, "peso": float(peso) if peso > 0 else None,
                "items": dict(est["resp"]), "autoinformado": True}]
            est.update(paso=0, resp={})
            st.rerun()
        if c2.button("Empezar de nuevo", width="stretch", key=f"creset_{pid}"):
            est.update(paso=0, resp={})
            st.rerun()


def evento_siguiente_md(inicio=None):
    """Tabla descriptiva (Aalen-Johansen) del evento siguiente, leída del JSON (solo agregados)."""
    es = modelo_json().get("evento_siguiente")
    if not es:
        return None
    grupos = {"bulbar": "inicio_bulbar", "no_bulbar": "inicio_no_bulbar"}
    g = grupos.get(inicio, "todos")
    filas = []
    for clave, desde, otro in [("desde_gastrostomia", "Tras la gastrostomía", "VNI"),
                               ("desde_vni", "Tras la VNI", "gastrostomía")]:
        r = es[clave][g]
        filas.append(f"| {desde} | {otro}: {pct(r['otro_tratamiento_6m'])} / {pct(r['otro_tratamiento_12m'])} | "
                     f"muerte: {pct(r['muerte_6m'])} / {pct(r['muerte_12m'])} | {r['n']:,} |")
    titulo = {"todos": "todos los pacientes", "inicio_bulbar": "inicio bulbar",
              "inicio_no_bulbar": "inicio no bulbar"}[g]
    return (f"Datos **descriptivos** de PRO-ACT ({titulo}), no una predicción para este paciente: "
            "proporción que recibe el otro tratamiento o fallece a los 6 / 12 meses del primero.\n\n"
            "| Primer evento | Otro tratamiento (6 / 12 m) | Muerte (6 / 12 m) | Pacientes |\n|---|---|---|---|\n"
            + "\n".join(filas) + "\n\n" + es.get("nota", ""))


def sobre_el_modelo():
    st.subheader("Sobre el modelo")
    st.markdown(
        "**Qué predice.** En cada visita, la probabilidad de que en los próximos 3, 6 y 12 meses el "
        "primer evento sea: solo gastrostomía, solo ventilación no invasiva (VNI), ambas en el mismo "
        "intervalo, o muerte sin ninguna de las dos (riesgos competitivos). La cifra clave es "
        "**P(respiración antes o a la vez que la nutrición) = solo VNI + ambas**: si es alta, conviene "
        "plantear antes la gastrostomía. Son tratamientos *recibidos* en los ensayos, no la necesidad "
        "clínica.\n\n"
        "**Cómo.** Regresión logística multinomial en tiempo discreto con *landmarks* (cada visita es "
        "un punto de partida), con variables clínicas interpretables. Validación cruzada de 5 folds por "
        "paciente.")
    with st.expander("Datos y diagrama de flujo de pacientes (TRIPOD)"):
        ruta = DOCS / "flujo_pacientes.md"
        st.markdown(ruta.read_text(encoding="utf-8") if ruta.exists() else "_(no disponible)_")
    with st.expander("Discriminación y calibración"):
        st.markdown(seccion_md(RES / "metricas.md", "Resultado principal"))
        imagen("calibracion_landmark_primera.png", "Calibración (validación cruzada), primera visita")
    with st.expander("Comparación con Lizio 2026 (AF-PM)"):
        st.markdown(seccion_md(RES / "robustez.md", "B. Comparación con Lizio"))
        imagen("robustez_lizio_calibracion.png")
    with st.expander("Utilidad clínica (curva de decisión)"):
        st.markdown(seccion_md(RES / "utilidad.md", "Conclusión"))
        imagen("utilidad_curva_decision.png")
    with st.expander("¿Qué viene después? (descriptivo)"):
        txt = evento_siguiente_md()
        st.markdown(txt or "_(No disponible)_")
        imagen("evento_siguiente.png")
    with st.expander("Voz (VOC-ALS): resultado, no se usa en el cálculo"):
        st.markdown(seccion_md(RES / "voz.md", "Conclusión"))
        imagen("voz_degradacion.png")
    with st.expander("Limitaciones"):
        st.markdown(
            "- Pacientes de **ensayos clínicos** (PRO-ACT), más jóvenes y leves que en consulta; tiempos "
            "contados desde la entrada al ensayo.\n"
            "- **Solo validación interna** (validación cruzada); falta la externa (ASSESS ALL ALS).\n"
            "- Gastrostomía y VNI se deducen del ALSFRS-R (Q3 <= 1 o Q5b; R3 <= 3) y se fechan en la "
            "visita en que se detectan (retraso mediano ~20 días).\n"
            "- La muerte solo cuenta como evento si ocurre <= 30 días tras la última visita: la "
            "probabilidad de muerte está infraestimada.\n"
            "- Si falta la fecha de inicio de síntomas (sin ΔFS), la predicción respiratoria es menos "
            "fiable.\n"
            "- Las covariables se congelan en la visita: hay que actualizar la predicción en cada visita.")
    with st.expander("Citas"):
        st.markdown(
            "- **PRO-ACT:** Atassi N, et al. The PRO-ACT database: design, initial analyses, and "
            "predictive features. *Neurology*. 2014;83(19):1719-1725.\n"
            "- **Lizio A**, Lops J, Farè M, Pezzera S, Piras R, Sideri R, Tornabene D, Lunetta C, "
            "Diamanti L, Sansone VA, Cerri F. Development and validation of predictive models for "
            "6-month gastrostomy timing in amyotrophic lateral sclerosis. *BMJ Neurol Open*. "
            "2026;8:e001336. doi:10.1136/bmjno-2025-001336 (modelo AF-PM, referencia de comparación).\n"
            "- **Roche JC, et al.** A proposed staging system for amyotrophic lateral sclerosis. "
            "*Brain*. 2012;135(3):847-852 (estadiaje de King's).\n"
            "- **Dubbioso R, et al.** Voice signals database of ALS patients with different dysarthria "
            "severity and healthy controls. *Scientific Data*. 2024;11:800 (VOC-ALS).")


def informe_html(p, c):
    r = c["riesgos"]
    filas = "".join(
        f"<tr><td>{NOMBRE_CAT[k]}</td>" + "".join(f"<td>{pct(r[h][k])}</td>" for h in (3, 6, 12)) + "</tr>"
        for k in ["solo_gastrostomia", "solo_vni", "ambos", "muerte", "respiracion_antes_o_a_la_vez"])
    x = c["x"]
    datos = "".join(f"<li>{html.escape(motor.NOMBRES.get(k, k))}: "
                    f"{'—' if v is None else (f'{v:.2f}' if isinstance(v, float) else html.escape(str(v)))}</li>"
                    for k, v in x.items() if k != "mes")
    avisos = "".join(f"<li>{html.escape(a['mensaje'])}</li>" for a in c["avisos"])
    grafico = fig_cif(c["cif"]).to_html(full_html=False, include_plotlyjs=True)
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<title>Informe de predicción · ELA</title>
<style>body{{font-family:sans-serif;background:{FONDO};color:#0F172A;max-width:900px;margin:auto;padding:1rem}}
h1,h2{{color:{AZUL}}} table{{border-collapse:collapse}} td,th{{border:1px solid #CBD5E1;padding:6px 10px}}
.pie{{margin-top:2rem;padding:0.8rem;background:{AZUL};color:white;font-size:0.9rem}}</style></head><body>
<h1>Informe de predicción</h1>
<p><b>{html.escape(p['nombre'])}</b> · predicción desde la visita del mes {c['visita']['mes']}.
Generado en la sesión de la app; no se ha guardado en ningún servidor.</p>
<h2>Incidencia acumulada del primer evento</h2>
<table><tr><th></th><th>3 meses</th><th>6 meses</th><th>12 meses</th></tr>{filas}</table>
{grafico}
<h2>Valores usados</h2><ul>{datos}</ul>
{'<h2>Avisos</h2><ul>' + avisos + '</ul>' if avisos else ''}
<div class="pie">{html.escape(PIE)}</div></body></html>"""


# --------------------------------------------------------------------------- #
def main():
    st.set_page_config(page_title="ELA · ¿Respiración o nutrición primero?", layout="wide")
    estilo()
    if "pacientes" not in st.session_state:
        st.session_state.pacientes = copy.deepcopy(EJEMPLOS)
        st.session_state.sel = "B"
    pacientes = st.session_state.pacientes

    st.title("¿Respiración o nutrición primero?")
    st.caption("Predicción dinámica de gastrostomía, ventilación no invasiva y muerte en ELA. "
               "Lo que introduzca vive solo en esta sesión: no se guarda ni se envía.")

    with st.sidebar:
        st.markdown("### Paciente")
        st.session_state.sel = st.selectbox(
            "Paciente seleccionado", list(pacientes), index=list(pacientes).index(st.session_state.sel),
            format_func=lambda k: pacientes[k]["nombre"])
        st.markdown("### Semáforo")
        H = st.radio("Horizonte", [12, 6], format_func=lambda h: f"{h} meses", horizontal=True)
        bajo, alto = st.slider("Umbrales (%) de P(respiración antes o a la vez)", 5, 60, (20, 30))
        st.caption("Según la curva de decisión, el modelo aporta más beneficio neto que plantearlo a "
                   "todos, a nadie o usar una regla simple entre el 12 % y el 50 % a 12 meses "
                   "(7 %-28 % a 6 meses).")

    tab_n, tab_p, tab_s = st.tabs(["Neurólogo", "Paciente y familia", "Sobre el modelo"])
    with tab_n:
        panel(pacientes, bajo, alto, H)
        formulario_visita("nuevo", nuevo=True)
        ficha(st.session_state.sel, bajo, alto, H)
    with tab_p:
        vista_paciente(st.session_state.sel, bajo, alto)
    with tab_s:
        sobre_el_modelo()


main()

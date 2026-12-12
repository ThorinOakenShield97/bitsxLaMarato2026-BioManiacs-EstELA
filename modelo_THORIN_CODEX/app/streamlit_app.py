"""Demo de consulta para el modelo super-landmark de PRO-ACT.

La app carga solo coeficientes agregados. No persiste los valores que introduce el usuario.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Estimación ELA · modelo Codex", page_icon="🫁", layout="wide")

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "results" / "modelo_coeficientes.json"
CATEGORIES = ["sin_evento", "solo_gastrostomia", "solo_vni", "ambos", "muerte"]
HORIZONS = [3, 6, 12]


@st.cache_data
def load_model():
    with MODEL_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def make_features(model, values, month):
    """Reproduce el diseño del modelo; ausentes se imputan con medianas del train."""
    medians = model["medianas_imputacion"]
    missing_indicators = set(model.get("indicadores_ausente", []))
    x = {
        "const": 1.0,
        "vc_ausente": float(values["vc"] is None),
        "peso_pct_cambio_ausente": float(values["peso_pct_cambio"] is None),
        "dfs_ausente": float(values["dfs"] is None),
        "pend_bulbar_ausente": float(values["pend_bulbar"] is None),
        "pend_vc_ausente": float(values["pend_vc"] is None),
        "edad_ausente": float(values["edad"] is None),
        "bulbar": medians["bulbar"] if values["bulbar"] is None else values["bulbar"],
        "respiratoria": medians["respiratoria"] if values["respiratoria"] is None else values["respiratoria"],
        "vc": medians["vc"] if values["vc"] is None else values["vc"],
        "peso_pct_cambio": (medians["peso_pct_cambio"] if values["peso_pct_cambio"] is None
                            else values["peso_pct_cambio"]),
        "dfs": medians["dfs"] if values["dfs"] is None else values["dfs"],
        "pend_bulbar": medians["pend_bulbar"] if values["pend_bulbar"] is None else values["pend_bulbar"],
        "pend_vc": medians["pend_vc"] if values["pend_vc"] is None else values["pend_vc"],
        "edad": medians["edad"] if values["edad"] is None else values["edad"],
        "meses_desde_inicio": (medians["meses_desde_inicio"]
                               if values["meses_desde_inicio"] is None else values["meses_desde_inicio"]),
        "sexo_mujer": model.get("moda_sexo_mujer", 0.0) if values["sexo"] == "No consta"
                      else float(values["sexo"] == "Mujer"),
        "vc_SVC": float(values["vc_tipo"] == "SVC"),
        "inicio_bulbar": float(values["inicio"] == "Bulbar"),
        "inicio_desconocido": float(values["inicio"] == "Desconocido"),
        "s": float(month),
        "s2": float(month * month),
    }
    # El modelo conserva únicamente los indicadores presentes en train.
    for key in list(x):
        if key.endswith("_ausente") and key not in missing_indicators:
            x.pop(key)
    return x


def predict_cif(model, values):
    """Calcula incidencias acumuladas mes a mes para las cinco causas."""
    coefficients = model["coeficientes"]
    use_explicit_reference = "sin_evento" in coefficients
    survival = 1.0
    cif = np.zeros(5, dtype=float)
    output = []

    for month in range(1, model["horizonte_max_meses"] + 1):
        x = make_features(model, values, month)
        logits = []
        for category in CATEGORIES:
            if category in coefficients:
                beta = coefficients[category]
                logits.append(sum(float(beta.get(name, 0.0)) * value for name, value in x.items()))
            elif category == "sin_evento" and not use_explicit_reference:
                logits.append(0.0)  # referencia de statsmodels MNLogit
            else:
                logits.append(0.0)
        logits = np.asarray(logits, dtype=float)
        probs = np.exp(logits - logits.max())
        probs /= probs.sum()
        cif[1:] += survival * probs[1:]
        survival *= probs[0]
        if month in HORIZONS:
            output.append({
                "Meses": month,
                "Gastrostomía primero": cif[1],
                "VNI primero": cif[2],
                "Ambos en el mismo intervalo": cif[3],
                "Respiración antes o a la vez": cif[2] + cif[3],
                "Muerte antes de los tratamientos": cif[4],
                "Sin evento": survival,
            })
    return pd.DataFrame(output)


def optional_number(label, default, min_value, max_value, step, help_text):
    missing = st.checkbox(f"{label}: no consta", key=f"missing_{label}")
    value = st.number_input(label, min_value=min_value, max_value=max_value, value=float(default),
                            step=float(step), disabled=missing, help=help_text)
    return None if missing else float(value)


st.title("Evolución nutricional y respiratoria en ELA")
st.caption("Prototipo exploratorio del modelo super-landmark entrenado con PRO-ACT")

model = load_model()
st.info(
    "Introduce los datos disponibles en la visita actual. Para actualizar la estimación en una "
    "visita posterior, vuelve a introducir las medidas recientes. La app no guarda estas entradas."
)

left, right = st.columns(2)
with left:
    st.subheader("Función y nutrición")
    bulbar = optional_number("Subescala bulbar · 0–12", 10, 0, 12, 1,
                             "Suma de habla, salivación y deglución; menor puntuación indica más afectación.")
    respiratory = optional_number("Subescala respiratoria · 4–12", 10, 4, 12, 1,
                                  "Suma respiratoria de disnea, ortopnea e insuficiencia respiratoria. En los landmarks en riesgo, R3 > 3.")
    vc = optional_number("Capacidad vital · % del previsto", 80, 10, 200, 1,
                         "Introduce el último valor disponible. Elige si procede de FVC o SVC.")
    vc_type = st.selectbox("Tipo de medida", ["FVC", "SVC"])
    weight_change = optional_number("Cambio de peso desde basal · %", -5, -50, 40, 0.5,
                                    "Valor negativo representa pérdida de peso.")
    dfs = optional_number("ΔFS · puntos por mes", 0.5, 0, 4, 0.1,
                          "Tasa de progresión funcional calculada hasta esta visita.")

with right:
    st.subheader("Evolución y datos generales")
    pend_bulbar = optional_number("Pendiente bulbar · puntos por mes", -0.1, -4, 4, 0.1,
                                  "Pendiente estimada con visitas previas; suele ser negativa si hay deterioro.")
    pend_vc = optional_number("Pendiente de capacidad vital · % por mes", -1.5, -50, 50, 0.5,
                              "Pendiente estimada con medidas previas.")
    age = optional_number("Edad · años", 60, 18, 100, 1, "Edad en la visita actual.")
    onset_months = optional_number("Meses desde el inicio de síntomas", 24, 0, 180, 1,
                                   "Duración de enfermedad en la visita actual.")
    sex = st.selectbox("Sexo", ["No consta", "Mujer", "Hombre"])
    onset = st.selectbox("Inicio de síntomas", ["No bulbar", "Bulbar", "Desconocido"])

st.subheader("Comprobación de criterios ya alcanzados")
elig1, elig2, elig3 = st.columns(3)
with elig1:
    q3 = st.selectbox("Q3 · deglución", [4, 3, 2, 1, 0],
                      help="Q3 ≤ 1 cumple el criterio nutricional del desenlace.")
with elig2:
    q5b = st.checkbox("Q5b con gastrostomía informado")
with elig3:
    r3 = st.selectbox("R3 · insuficiencia respiratoria", [4, 3, 2, 1, 0, "No consta"],
                      help="R3 ≤ 3 cumple el criterio respiratorio del desenlace.")

if q3 <= 1 or q5b or (isinstance(r3, int) and r3 <= 3):
    st.error("La persona ya cumple un criterio de evento del modelo. Esta estimación de primer evento no aplica.")
    st.stop()
if r3 == "No consta":
    st.error("El modelo se entrenó en landmarks con R3 disponible y > 3; no se puede estimar con R3 ausente.")
    st.stop()

values = {
    "bulbar": bulbar, "respiratoria": respiratory, "vc": vc,
    "peso_pct_cambio": weight_change, "dfs": dfs,
    "pend_bulbar": pend_bulbar, "pend_vc": pend_vc, "edad": age,
    "meses_desde_inicio": onset_months, "sexo": sex, "vc_tipo": vc_type, "inicio": onset,
}
if dfs is None:
    st.warning(
        "Falta el ΔFS (tasa de progresión funcional). En la validación disponible, la "
        "discriminación de VNI fue menor en este subgrupo (AUC ≈ 0,56 a 12 meses frente a "
        "≈ 0,70 en el conjunto). Interpreta con especial cautela los riesgos de VNI, ambos "
        "y respiración antes o a la vez."
    )
pred = predict_cif(model, values)

st.subheader("Riesgo acumulado estimado")
cols = st.columns(3)
for col, horizon in zip(cols, HORIZONS):
    row = pred[pred.Meses == horizon].iloc[0]
    col.metric(f"A {horizon} meses · respiración antes o a la vez",
               f"{100*row['Respiración antes o a la vez']:.1f} %")
    col.metric(f"A {horizon} meses · gastrostomía primero",
               f"{100*row['Gastrostomía primero']:.1f} %")

chart = pred.set_index("Meses")[["Gastrostomía primero", "VNI primero",
                                  "Ambos en el mismo intervalo", "Muerte antes de los tratamientos"]]
st.line_chart(chart, y_label="Incidencia acumulada estimada")
st.dataframe(pred.style.format({c: "{:.1%}" for c in pred.columns if c != "Meses"}),
             use_container_width=True, hide_index=True)

st.caption(
    f"Ajuste: {model['metodo_ajuste']}. En este modelo, gastrostomía y VNI son tratamientos "
    "registrados en PRO-ACT, no necesidad clínica. Estimaciones experimentales: no sustituyen "
    "la valoración del equipo asistencial."
)

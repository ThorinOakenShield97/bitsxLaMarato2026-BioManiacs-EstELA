import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from config import ARTIFACT_DIR, MODEL_DIR, STATE_NAMES, CLASS_NAMES
from predict import (
    load_models, load_calibrators, predict_curve, predict_risks_calibrated,
    calibrate_curve, explain_contrib, example_subjects, subject_visits,
)

st.set_page_config(
    page_title="ELA · Gastrostomia i insuficiència respiratòria",
    page_icon="🫁",
    layout="wide",
)

COLORS = {
    "peg": "#d62728",
    "niv": "#1f77b4",
    "both": "#9467bd",
    "death": "#2c2c2c",
    "event_free": "#2ca02c",
}
CAUSE_LABEL = {
    "peg": "PEG primer",
    "niv": "NIV / insuficiència respiratòria primer",
    "both": "PEG i NIV al mateix moment",
    "death": "Mort",
    "event_free": "Sense esdeveniment",
    "next_niv": "Proper esdeveniment: NIV",
    "next_peg": "Proper esdeveniment: PEG",
    "next_death": "Proper esdeveniment: mort",
}


@st.cache_resource
def get_models():
    return load_models()


@st.cache_data
def get_calibrators():
    return load_calibrators()


@st.cache_data
def get_landmarks():
    return pd.read_parquet(ARTIFACT_DIR / "landmarks.parquet")


@st.cache_data
def get_metrics():
    p = ARTIFACT_DIR / "metrics.json"
    if not p.exists():
        return {}
    with open(p) as f:
        return json.load(f)


@st.cache_data
def get_medians():
    lm = pd.read_parquet(ARTIFACT_DIR / "landmarks.parquet",
                         columns=["vent_pct_last", "weight_kg_last", "bulbar",
                                  "respiratory_r"])
    return lm.median(numeric_only=True).to_dict()


def fmt_pct(x):
    return f"{100 * x:.1f}%"


def pct_delta(new, old):
    return f"{100 * (new - old):+.1f} pp"


def primary_causes(state):
    return {
        0: ["peg", "niv", "both", "death"],
        1: ["niv", "death"],
        2: ["peg", "death"],
        3: ["death"],
    }[state]


def curve_figure(curve, state, height=380):
    fig = go.Figure()
    for cause in CLASS_NAMES[state][1:]:
        fig.add_trace(go.Scatter(
            x=curve["month"], y=curve[f"cif_{cause}"], mode="lines",
            name=CAUSE_LABEL.get(cause, cause),
            line=dict(color=COLORS.get(cause), width=3),
        ))
    fig.add_trace(go.Scatter(
        x=curve["month"], y=curve["event_free"], mode="lines",
        name=CAUSE_LABEL["event_free"],
        line=dict(color=COLORS["event_free"], width=3, dash="dot"),
    ))
    fig.add_vline(x=6, line_dash="dash", line_color="#888")
    fig.update_layout(
        height=height, xaxis_title="Mesos des de la visita",
        yaxis_title="Probabilitat acumulada", yaxis_range=[0, 1],
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        margin=dict(l=10, r=10, t=30, b=10),
    )
    return fig


def delta_figure(base_risks, new_risks, state):
    causes = primary_causes(state)
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=[CAUSE_LABEL.get(c, c) for c in causes],
        y=[100 * base_risks[f"{c}_6m"] for c in causes],
        name="Actual", marker_color="#9aa0a6",
    ))
    fig.add_trace(go.Bar(
        x=[CAUSE_LABEL.get(c, c) for c in causes],
        y=[100 * new_risks[f"{c}_6m"] for c in causes],
        name="Escenari", marker_color="#1f77b4",
    ))
    fig.update_layout(
        barmode="group", height=360, yaxis_title="Risc a 6 mesos (%)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        margin=dict(l=10, r=10, t=30, b=10),
    )
    return fig


def calibration_figure(path, title):
    if not path.exists():
        return None, None
    tab = pd.read_csv(path)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=[0, 1], y=[0, 1], mode="lines", name="Calibratge perfecte",
        line=dict(color="#888", dash="dash"),
    ))
    fig.add_trace(go.Scatter(
        x=tab["pred"], y=tab["obs"], mode="markers+lines",
        marker=dict(size=np.clip(tab["n"] / 150, 6, 22), color="#d62728"),
        name="Model",
    ))
    fig.update_layout(
        title=title, height=360, xaxis_title="Risc predit", yaxis_title="Risc observat (IPCW)",
        xaxis_range=[0, 1], yaxis_range=[0, 1],
        margin=dict(l=10, r=10, t=40, b=10),
    )
    return fig, tab


def subgroup_figure(state):
    path = ARTIFACT_DIR / (
        "subgroups_state0_anypeg_calibrated.csv" if state == 0
        else f"subgroups_state{state}_calibrated.csv")
    if not path.exists():
        return None, None
    tab = pd.read_csv(path)
    tab = tab[tab["subgroup"].isin(["onset_group", "sex_group", "age_group"])]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=tab["subgroup"] + " · " + tab["level"],
        y=100 * tab["predicted"], name="Predit", marker_color="#9aa0a6"))
    fig.add_trace(go.Bar(
        x=tab["subgroup"] + " · " + tab["level"],
        y=100 * tab["observed"], name="Observat", marker_color="#1f77b4"))
    fig.update_layout(
        barmode="group", height=380, yaxis_title="Risc a 6 mesos (%)",
        xaxis_tickangle=-30,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        margin=dict(l=10, r=10, t=30, b=10),
    )
    return fig, tab


def main():
    models = get_models()
    cal = get_calibrators()
    lm = get_landmarks()
    metrics = get_metrics()
    medians = get_medians()

    if len(models) < 4:
        st.error("Falten models entrenats a artifacts/models. Executa src/train.py.")
        st.stop()

    st.title("Gastrostomia, ventilació no invasiva i mort en l'ELA")
    st.caption(
        "Predicció dinàmica a cada visita. Model d'esdeveniments competitius "
        "per estat clínic, entrenat amb PRO-ACT. Eina de recerca, no de decisió clínica."
    )

    examples = example_subjects(lm)
    labels = list(examples.keys())
    if not labels:
        st.error("No s'han trobat pacients d'exemple.")
        st.stop()

    with st.sidebar:
        st.header("Pacient i visita")
        label = st.selectbox("Pacient d'exemple", labels)
        sid = examples[label]
        visits = subject_visits(lm, sid)
        if visits.empty:
            st.error("Pacient sense visites.")
            st.stop()
        state0 = visits[visits["state"] == 0]
        default_idx = int(state0.index[0]) if not state0.empty else len(visits) - 1
        vidx = st.selectbox(
            "Visita",
            options=list(visits.index),
            index=default_idx,
            format_func=lambda i: (
                f"Dia {visits.loc[i, 't']:.0f} · {STATE_NAMES[int(visits.loc[i, 'state'])]}"
                f" · ALSFRS {visits.loc[i, 'alsfrs_total10']:.0f}"
                if np.isfinite(visits.loc[i, "alsfrs_total10"]) else
                f"Dia {visits.loc[i, 't']:.0f} · {STATE_NAMES[int(visits.loc[i, 'state'])]}"
            ),
        )
        vrow = visits.loc[vidx]
        full = lm[(lm["subject_id"] == sid) & (lm["t"] == vrow["t"])].iloc[0]
        state = int(full["state"])
        st.divider()
        st.write(f"**Subjecte {sid}** · {label}")
        st.write(f"Edat a la visita: {full['age_at_visit']:.0f} anys")
        st.write(f"Estat: **{STATE_NAMES[state]}**")
        st.write(f"Temps des de l'inici: {full['months_since_onset']:.1f} mesos")
        with st.expander("Trajectòria observada (per a docència)"):
            for name, col in [("PEG", "t_peg"), ("NIV", "t_niv"), ("Mort", "t_death")]:
                val = full[col]
                st.write(f"{name}: {'—' if not np.isfinite(val) else f'dia {val:.0f}'}")
            st.caption("No s'utilitza com a variable del model.")

    model = models[state]
    risks = predict_risks_calibrated(models, cal, full, state, horizons=(6,))
    raw_curve, _, _ = predict_curve(model, full, state, months=24)
    curve = calibrate_curve(raw_curve, cal, state)

    left, right = st.columns([1.05, 1.0], gap="large")
    with left:
        st.subheader("Risc actual a 6 mesos")
        causes = primary_causes(state)
        cols = st.columns(len(causes) + 1)
        for i, cause in enumerate(causes):
            cols[i].metric(CAUSE_LABEL.get(cause, cause), fmt_pct(risks[f"{cause}_6m"]))
        cols[-1].metric("Sense esdeveniment", fmt_pct(risks["eventfree_6m"]))
        st.caption(
            "El risc de PEG i el de NIV són riscos d'esdeveniment **primer**; "
            "'tots dos' indica el mateix dia de visita. La mort competeix amb tots dos. "
            "Els riscos mostrats passen per una capa de calibratge isotònic validada "
            "de manera creuada."
        )
        summary = pd.DataFrame({
            "Horitzó": ["6 mesos", "12 mesos", "24 mesos"],
        })
        r12 = predict_risks_calibrated(models, cal, full, state, horizons=(6, 12, 24))
        for cause in causes:
            summary[CAUSE_LABEL.get(cause, cause)] = [
                fmt_pct(r12[f"{cause}_6m"]),
                fmt_pct(r12[f"{cause}_12m"]),
                fmt_pct(r12[f"{cause}_24m"]),
            ]
        summary["Sense esdeveniment"] = [
            fmt_pct(r12["eventfree_6m"]), fmt_pct(r12["eventfree_12m"]),
            fmt_pct(r12["eventfree_24m"])]
        st.dataframe(summary, hide_index=True, width="stretch")
    with right:
        st.subheader("Corba de risc acumulat")
        st.plotly_chart(curve_figure(curve, state), width="stretch")

    st.divider()
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Què passaria si…", "Per què aquest risc?", "Si ja ha passat un esdeveniment",
        "Equitat i validació", "Metodologia",
    ])

    with tab1:
        st.subheader("Escenari contrafactual")
        st.caption(
            "Modifica factors clínics i de nutrició. Els canvis són hipotètics i "
            "no impliquen causalitat."
        )
        c1, c2, c3, c4 = st.columns(4)
        v0 = full["vent_pct_last"] if np.isfinite(full["vent_pct_last"]) else medians["vent_pct_last"]
        w0 = full["weight_kg_last"] if np.isfinite(full["weight_kg_last"]) else medians["weight_kg_last"]
        b0 = full["bulbar"] if np.isfinite(full["bulbar"]) else medians["bulbar"]
        r0 = full["respiratory_r"] if np.isfinite(full["respiratory_r"]) else medians["respiratory_r"]
        with c1:
            vent = st.slider("FVC / capacitat vital (% predita)", 0, 100, int(np.clip(v0, 0, 100)))
        with c2:
            weight = st.slider("Pes (kg)", 30, 130, int(np.clip(w0, 30, 130)))
        with c3:
            bulbar = st.slider("Funció bulbar (0-12)", 0, 12, int(np.clip(b0, 0, 12)))
        with c4:
            resp = st.slider("Funció respiratòria R (0-12)", 0, 12, int(np.clip(r0, 0, 12)))
        mod = full.copy()
        mod["vent_pct_last"] = float(vent)
        mod["weight_kg_last"] = float(weight)
        mod["bulbar"] = float(bulbar)
        mod["respiratory_r"] = float(resp)
        new_risks = predict_risks_calibrated(models, cal, mod, state, horizons=(6,))
        st.plotly_chart(delta_figure(risks, new_risks, state), width="stretch")
        rows = []
        for cause in causes:
            rows.append({
                "Esdeveniment": CAUSE_LABEL.get(cause, cause),
                "Actual": fmt_pct(risks[f"{cause}_6m"]),
                "Escenari": fmt_pct(new_risks[f"{cause}_6m"]),
                "Canvi": pct_delta(new_risks[f"{cause}_6m"], risks[f"{cause}_6m"]),
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    with tab2:
        st.subheader("Impulsors del risc (LightGBM pred_contrib)")
        options = [c for c in CLASS_NAMES[state][1:]]
        target = st.selectbox(
            "Esdeveniment a explicar", options,
            format_func=lambda c: CAUSE_LABEL.get(c, c))
        contrib = explain_contrib(model, full, state, target, months=6)
        colors = ["#d62728" if v > 0 else "#2ca02c" for v in contrib["contribution"]]
        fig = go.Figure(go.Bar(
            x=contrib["contribution"], y=contrib["feature"], orientation="h",
            marker_color=colors,
        ))
        fig.update_layout(
            height=400, xaxis_title="Contribució (log-odds; positiu ↑ risc)",
            yaxis=dict(autorange="reversed"),
            margin=dict(l=10, r=10, t=20, b=10),
        )
        st.plotly_chart(fig, width="stretch")
        st.caption(
            "Contribucions mitjanes dels primers 6 mesos, ponderades per la "
            "probabilitat de seguir sense esdeveniment. No són efectes causals."
        )
        imp_path = MODEL_DIR / f"feature_importance_state{state}.csv"
        if imp_path.exists():
            with st.expander("Importància global de variables"):
                imp = pd.read_csv(imp_path).head(20)
                st.dataframe(imp[["feature", "gain"]], hide_index=True,
                             width="stretch")

    with tab3:
        st.subheader("Si la PEG o la NIV ja ha passat: què ve després?")
        if state == 0:
            st.write(
                "Aquesta secció mostra el model condicional. Amb l'estat actual "
                "encara no ha passat cap esdeveniment; els models d'estat 1, 2 i 3 "
                "deixen fer el següent pas de la trajectòria."
            )
            for first, new_state, ms in [
                ("PEG primer", 1, "months_since_peg"),
                ("NIV primer", 2, "months_since_niv"),
            ]:
                r = full.copy()
                r["state"] = new_state
                r["had_peg"] = 1.0 if new_state == 1 else 0.0
                r["had_niv"] = 1.0 if new_state == 2 else 0.0
                r["months_since_peg"] = 6.0 if new_state == 1 else np.nan
                r["months_since_niv"] = 6.0 if new_state == 2 else np.nan
                rr = predict_risks_calibrated(
                    models, cal, r, new_state, horizons=(6, 12))
                st.markdown(f"**Si {first} (landmark a 6 mesos)**")
                cols = st.columns(3)
                if new_state == 1:
                    cols[0].metric("NIV o mort a 6 mesos",
                                   fmt_pct(rr["niv_6m"] + rr["death_6m"]))
                    cols[1].metric("NIV a 12 mesos", fmt_pct(rr["niv_12m"]))
                    cols[2].metric("Mort a 12 mesos", fmt_pct(rr["death_12m"]))
                else:
                    cols[0].metric("PEG o mort a 6 mesos",
                                   fmt_pct(rr["peg_6m"] + rr["death_6m"]))
                    cols[1].metric("PEG a 12 mesos", fmt_pct(rr["peg_12m"]))
                    cols[2].metric("Mort a 12 mesos", fmt_pct(rr["death_12m"]))
        else:
            st.write(
                f"Estat actual: **{STATE_NAMES[state]}**. El model d'aquest estat "
                "estima el proper esdeveniment (o la mort) des d'aquí."
            )
            st.plotly_chart(curve_figure(curve, state), width="stretch")
        st.caption(
            "Els models d'estat són condicionals: un cop ha passat un esdeveniment, "
            "la predicció es recalcula amb l'estat i el temps des de l'esdeveniment."
        )

    with tab4:
        st.subheader("Validació i equitat")
        st.write(
            "Validació creuada de 5 folds agrupada per pacient. Mètriques a 6 mesos "
            "(180 dies). L'AUC completa només usa pacients amb resultat observat; "
            "l'AUC IPCW ajusta per censura. El Brier calibrat correspon a la capa "
            "isotònica validada de manera creuada."
        )
        rows = []
        display = {
            0: ["peg", "niv", "anypeg", "anyniv"],
            1: ["next_niv", "next_death"],
            2: ["next_peg", "next_death"],
            3: ["next_death"],
        }
        for s in range(4):
            m = metrics.get(str(s), {})
            for cause in display[s]:
                rows.append({
                    "Estat": STATE_NAMES[s],
                    "Esdeveniment": CAUSE_LABEL.get(cause, cause),
                    "AUC completa": m.get(f"auc_{cause}_cc"),
                    "AUC IPCW": m.get(f"auc_{cause}"),
                    "AUC baseline": m.get(f"baseline_auc_{cause}_cc"),
                    "Brier IPCW": m.get(f"brier_{cause}"),
                    "Brier calibrat": m.get(f"brier_{cause}_cal"),
                })
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

        c1, c2 = st.columns(2)
        with c1:
            fig, tab = calibration_figure(
                ARTIFACT_DIR / "calibration_state0_anypeg_calibrated.csv",
                "Calibratge · estat 0 · qualsevol PEG")
            if fig is not None:
                st.plotly_chart(fig, width="stretch")
        with c2:
            fig, tab = calibration_figure(
                ARTIFACT_DIR / "calibration_state0_niv_calibrated.csv",
                "Calibratge · estat 0 · NIV primer")
            if fig is not None:
                st.plotly_chart(fig, width="stretch")

        st.subheader("Equitat per subgrups")
        ssel = st.selectbox(
            "Estat per a l'anàlisi de subgrups", [0, 1, 2, 3],
            format_func=lambda s: STATE_NAMES[s])
        fig, tab = subgroup_figure(ssel)
        if fig is not None:
            st.plotly_chart(fig, width="stretch")
            with st.expander("Taula de subgrups"):
                st.dataframe(tab, hide_index=True, width="stretch")
        st.caption(
            "L'ELA afecta de manera diferent segons edat, sexe i lloc d'inici. "
            "Cal revisar el calibratge en subgrups abans de desplegar el model."
        )

    with tab5:
        st.subheader("Metodologia")
        st.markdown(
            """
**Dades.** PRO-ACT (ALSFRS-R, visites, demografia, història, FVC/SVC, vitals,
nutrició, NfL i analítiques). Es construeix una cohort amb visites on Q3
(deglució) i R3 (insuficiència respiratòria) estan disponibles.

**Esdeveniments.**
- PEG: `Q3_Swallowing <= 1` o `Q5b_Cutting_with_Gastrostomy` informat.
- NIV / insuficiència respiratòria: `R3_Respiratory_Insufficiency <= 3`.
- Mort: `F_PROACT_DEATHDATA.csv`.

**Model dinàmic.** A cada visita es defineix un estat: 0 (sense PEG ni NIV),
1 (només PEG), 2 (només NIV), 3 (PEG i NIV). Per a cada estat s'entrena un
LightGBM multiclasse sobre una expansió mensual de persones-període (24 mesos).
La sortida és un hazard mensual per al proper esdeveniment; la CIF acumulada
s'obté com `CIF_c(t) = Σ_k S(k−1) · h_c(k)`. Això permet actualitzar el risc a
cada visita i condicionar-lo a l'estat clínic.

**Validació.** 5 folds GroupKFold per pacient. Mètriques: AUC a 180 dies amb
casos complets i amb IPCW, Brier IPCW, C-index IPCW, calibratge per decils i
anàlisi de subgrups (edat, sexe, inici bulbar/limbar, funció bulbar).

**Limitacions.** PRO-ACT és observacional i retrospectiu; la PEG i la NIV no
són aleatoritzades. Hi ha censura informativa, visites irregulars i canvis de
pràctica clínica per país/època. El model prediu associacions, no efectes
causals. Cal validació externa i prospectiva abans de suport a decisions.
            """
        )
        st.info(
            "Consell: interpreta els riscos amb l'equip clínic. La decisió de PEG "
            "o NIV ha de considerar preferències del pacient, funció respiratòria, "
            "nutrició, qualitat de vida i context social."
        )

    st.divider()
    dl = pd.DataFrame([{
        "subject_id": sid, "t": full["t"], "state": STATE_NAMES[state],
        **{k: v for k, v in risks.items()},
    }])
    st.download_button(
        "Descarregar predicció (CSV)", dl.to_csv(index=False).encode("utf-8"),
        file_name=f"prediccio_{sid}_{int(full['t'])}.csv", mime="text/csv",
    )
    st.caption(
        "bitsxLaMarató 2026 · Repte 1 · model de recerca. No substitueix el judici clínic."
    )


if __name__ == "__main__":
    main()

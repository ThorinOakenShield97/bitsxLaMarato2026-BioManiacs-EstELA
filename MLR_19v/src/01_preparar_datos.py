#!/usr/bin/env python3
"""
01_preparar_datos.py
Construye las tablas de visitas y eventos de PRO-ACT siguiendo AGENT_CONTEXT.md.

Salidas:
  data/processed/visitas.parquet  -> una fila por paciente y visita ALSFRS (pacientes incluidos)
  data/processed/eventos.parquet  -> una fila por paciente (todos, con motivo de exclusión)
  docs/flujo_pacientes.md          -> diagrama de flujo TRIPOD
  docs/validacion_etiqueta_gastrostomia.md

Ejecutar desde cualquier sitio (rutas relativas a este archivo):
  .venv/bin/python modelo_FINAL/src/01_preparar_datos.py
"""
from pathlib import Path
import os

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------- #
# Constantes
# --------------------------------------------------------------------------- #
RAIZ = Path(__file__).resolve().parent.parent           # carpeta modelo_FINAL/
REPO = RAIZ.parent                                      # raíz del repo
DATOS = Path(os.environ.get(
    "PROACT_DATA_DIR",
    str(REPO / "../Datasets/2026_07_28_PROACT_ALL_FORMS/"),
)).expanduser()  # fuera del repo; override para esta instalación
SALIDA = RAIZ / "data/processed"
DOCS = RAIZ / "docs"

DIAS_MES = 30.44          # decisión 6
VENTANA_VC = 90           # decisión 4 (días)
VENTANA_PESO = 60         # decisión 4 (días)
SALTO_PESO = 0.30         # decisión 10 (±30 % entre medidas consecutivas)
ONSET_MIN, ONSET_MAX = -3650, 0   # decisión 11
VENTANA_PENDIENTE = 6 * DIAS_MES  # pendientes: medidas de los últimos 6 meses (días)
VENTANA_PEND_RESP = 3 * DIAS_MES  # modelo final: pendiente respiratoria de los últimos 3 meses
VENTANA_GRIP = 90                 # modelo final: fuerza de prensión, último valor <= 90 días
GRIP_MIN, GRIP_MAX = 0, 120       # kg plausibles (como zhip)
SPAN_MIN_PENDIENTE = 30           # >= 30 días entre la primera y la última medida
VC_MIN, VC_MAX = 10, 200          # % del previsto plausible
IMC_MIN, IMC_MAX = 12, 60         # IMC plausible

Q_ITEMS = ["Q1_Speech", "Q2_Salivation", "Q3_Swallowing", "Q4_Handwriting",
           "Q5a_Cutting_without_Gastrostomy", "Q5b_Cutting_with_Gastrostomy",
           "Q6_Dressing_and_Hygiene", "Q7_Turning_in_Bed", "Q8_Walking",
           "Q9_Climbing_Stairs", "Q10_Respiratory"]
R_ITEMS = ["R_1_Dyspnea", "R_2_Orthopnea", "R_3_Respiratory_Insufficiency"]
TOTALES = ["ALSFRS_Total", "ALSFRS_R_Total"]

# Variantes de "Gastrostomy tube insertion" en eventos adversos (minúsculas).
GASTRO_ESTRICTA = {"gastrostomy tube insertion"}
GASTRO_AMPLIA = GASTRO_ESTRICTA | {
    "gastrostomy", "percutaneous endoscopic gastrostomy", "feeding tube insertion",
    "jejunostomy", "jejunostomy tube insertion", "gastrojejunostomy"}
# (se excluyen a propósito complicaciones: "... site complication", "failure", etc.)


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #
def leer(nombre, cols=None):
    """Lee un CSV de PRO-ACT como texto ("" -> NaN) con subject_id entero."""
    df = pd.read_csv(DATOS / f"F_PROACT_{nombre}.csv", usecols=cols, dtype=str,
                     encoding="utf-8-sig")
    df["subject_id"] = pd.to_numeric(df["subject_id"], errors="coerce")
    return df.dropna(subset=["subject_id"]).astype({"subject_id": "int64"})


def a_numero(df, cols):
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def texto(s):
    return s.astype("object").where(s.notna(), None).map(
        lambda x: x.strip().lower() if isinstance(x, str) else np.nan)


def unir_ultimo(v, d, col_dia, tolerancia, cols):
    """Une a cada visita el último valor de d con col_dia <= dia (sin mirar el futuro)."""
    izq = v.sort_values("dia")
    der = d[["subject_id", col_dia] + cols].sort_values(col_dia)
    out = pd.merge_asof(izq, der, left_on="dia", right_on=col_dia, by="subject_id",
                        direction="backward", tolerance=float(tolerancia))
    return out.sort_values(["subject_id", "dia"]).reset_index(drop=True)


def pendiente_ventana(puntos, col_dia, col_y, consultas, ventana=None):
    """Pendiente MCO (unidades/mes) en cada fila de `consultas` (subject_id, dia) usando las
    medidas de `puntos` con dia - 6 meses <= col_dia <= dia (visita actual incluida).
    Exige >= 2 medidas y >= 30 días entre la primera y la última; si no, NaN."""
    pts = puntos.dropna(subset=[col_dia, col_y]).sort_values(["subject_id", col_dia])
    por_pac = {s: (g[col_dia].to_numpy(float), g[col_y].to_numpy(float))
               for s, g in pts.groupby("subject_id")}
    sid, dia = consultas["subject_id"].to_numpy(), consultas["dia"].to_numpy(float)
    out = np.full(len(consultas), np.nan)
    for i in range(len(consultas)):
        xy = por_pac.get(sid[i])
        if xy is None or np.isnan(dia[i]):
            continue
        x, y = xy
        lo = np.searchsorted(x, dia[i] - (VENTANA_PENDIENTE if ventana is None else ventana),
                             side="left")
        hi = np.searchsorted(x, dia[i], side="right")
        if hi - lo < 2 or x[hi - 1] - x[lo] < SPAN_MIN_PENDIENTE:
            continue
        xs, ys = x[lo:hi] / DIAS_MES, y[lo:hi]
        xc = xs - xs.mean()
        out[i] = (xc * (ys - ys.mean())).sum() / (xc * xc).sum()
    return out


def describir(x):
    x = pd.Series(x).dropna()
    if x.empty:
        return "sin datos"
    return (f"mediana {x.median():.0f} (P25 {x.quantile(.25):.0f}, P75 {x.quantile(.75):.0f}; "
            f"rango {x.min():.0f} a {x.max():.0f})")


# --------------------------------------------------------------------------- #
# 1. Visitas ALSFRS
# --------------------------------------------------------------------------- #
def cargar_alsfrs():
    a = leer("ALSFRS", ["subject_id", "ALSFRS_Delta"] + Q_ITEMS + R_ITEMS + TOTALES)
    a = a_numero(a, ["ALSFRS_Delta"] + Q_ITEMS + R_ITEMS + TOTALES)
    info = {"registros": len(a), "pacientes_registros": a.subject_id.nunique(),
            "registros_sin_delta": int(a.ALSFRS_Delta.isna().sum())}
    a = a.dropna(subset=["ALSFRS_Delta"]).copy()

    # Marcas de evento por registro, ANTES de agregar (cualquier registro del día cuenta).
    a["evt_gastro"] = ((a.Q3_Swallowing <= 1) |
                       a.Q5b_Cutting_with_Gastrostomy.notna()).astype(int)
    a["evt_vni"] = (a.R_3_Respiratory_Insufficiency <= 3).astype(int)
    a["es_alsfrs_r"] = a[R_ITEMS].notna().any(axis=1).astype(int)
    a["n_registros_dia"] = 1

    agg = {c: "mean" for c in Q_ITEMS + R_ITEMS + TOTALES}
    agg.update(evt_gastro="max", evt_vni="max", es_alsfrs_r="max", n_registros_dia="sum")
    v = (a.groupby(["subject_id", "ALSFRS_Delta"], as_index=False).agg(agg)
          .rename(columns={"ALSFRS_Delta": "dia"})
          .sort_values(["subject_id", "dia"]).reset_index(drop=True))
    info["dias_con_duplicados"] = int((v.n_registros_dia > 1).sum())

    # ALSFRS_R_Total: si falta pero están los 12 ítems, se calcula.
    q5 = v.Q5a_Cutting_without_Gastrostomy.fillna(v.Q5b_Cutting_with_Gastrostomy)
    items12 = pd.concat([v[["Q1_Speech", "Q2_Salivation", "Q3_Swallowing", "Q4_Handwriting"]],
                         q5.rename("Q5"),
                         v[["Q6_Dressing_and_Hygiene", "Q7_Turning_in_Bed", "Q8_Walking",
                            "Q9_Climbing_Stairs"]], v[R_ITEMS]], axis=1)
    suma = items12.sum(axis=1, skipna=False)
    v["alsfrs_r_total_calculado"] = (v.ALSFRS_R_Total.isna() & suma.notna()).astype(int)
    v["ALSFRS_R_Total"] = v.ALSFRS_R_Total.fillna(suma)
    v.loc[~v.ALSFRS_R_Total.between(0, 48), "ALSFRS_R_Total"] = np.nan

    v["bulbar"] = v.Q1_Speech + v.Q2_Salivation + v.Q3_Swallowing
    v["respiratoria"] = v.R_1_Dyspnea + v.R_2_Orthopnea + v.R_3_Respiratory_Insufficiency
    v["visita_n"] = v.groupby("subject_id").cumcount() + 1
    v["dia_visita_previa"] = v.groupby("subject_id").dia.shift()
    return v, info


# --------------------------------------------------------------------------- #
# 2. Capacidad vital
# --------------------------------------------------------------------------- #
def cargar_vc(nombre, col_delta, tipo):
    pct = [f"pct_of_Normal_Trial_{i}" for i in (1, 2, 3)]
    d = a_numero(leer(nombre, ["subject_id", col_delta] + pct), [col_delta] + pct)
    d = d.dropna(subset=[col_delta])
    vals = d[pct]
    fuera = vals.notna() & ~vals.apply(lambda c: c.between(VC_MIN, VC_MAX))
    con_valor = vals.notna().any(axis=1)
    d["vc"] = vals.where(~fuera).max(axis=1)     # máximo de los ensayos plausibles
    info = {"ensayos_descartados": int(fuera.to_numpy().sum()),
            "medidas_perdidas": int((con_valor & d.vc.isna()).sum())}
    d = d.dropna(subset=["vc"]).rename(columns={col_delta: "dia_vc"})
    d = d.groupby(["subject_id", "dia_vc"], as_index=False)["vc"].max()
    d["vc_tipo"] = tipo
    return d, info


def anadir_vc(v):
    fvc, info_f = cargar_vc("FVC", "Forced_Vital_Capacity_Delta", "FVC")
    svc, info_s = cargar_vc("SVC", "Slow_vital_Capacity_Delta", "SVC")

    m = unir_ultimo(v, fvc.rename(columns={"vc": "vc_fvc", "dia_vc": "dia_fvc"}),
                    "dia_fvc", VENTANA_VC, ["vc_fvc"])
    m = unir_ultimo(m, svc.rename(columns={"vc": "vc_svc", "dia_vc": "dia_svc"}),
                    "dia_svc", VENTANA_VC, ["vc_svc"])
    usa_fvc = m.vc_fvc.notna()
    m["vc"] = m.vc_fvc.where(usa_fvc, m.vc_svc)
    m["vc_tipo"] = np.where(usa_fvc, "FVC", np.where(m.vc_svc.notna(), "SVC", None))
    m["vc_dias_desde_medida"] = m.dia - np.where(usa_fvc, m.dia_fvc, m.dia_svc)
    m.loc[m.vc.isna(), "vc_dias_desde_medida"] = np.nan

    # Pendiente de capacidad vital: serie diaria (FVC si existe ese día, si no SVC);
    # regresión con las medidas de los 6 meses previos a la visita (incluida).
    serie = (pd.concat([fvc, svc]).sort_values(["subject_id", "dia_vc", "vc_tipo"])
               .drop_duplicates(["subject_id", "dia_vc"]).reset_index(drop=True))
    m["pend_vc"] = pendiente_ventana(serie, "dia_vc", "vc", m)
    info = {"vc_ensayos_descartados": info_f["ensayos_descartados"] + info_s["ensayos_descartados"],
            "vc_medidas_perdidas": info_f["medidas_perdidas"] + info_s["medidas_perdidas"]}
    return m.drop(columns=["dia_fvc", "dia_svc", "vc_fvc", "vc_svc"]), info


# --------------------------------------------------------------------------- #
# 3. Peso e IMC
# --------------------------------------------------------------------------- #
def anadir_peso(v):
    s = leer("VITALSIGNS", ["subject_id", "Weight", "Weight_Units", "Height", "Height_Units",
                            "Vital_Signs_Delta"])
    s = a_numero(s, ["Weight", "Height", "Vital_Signs_Delta"])

    # --- peso ---
    p = s.dropna(subset=["Weight", "Vital_Signs_Delta"]).copy()
    p = p[p.Weight > 0]
    p["u"] = texto(p.Weight_Units).map({"kilograms": "kg", "kg": "kg",
                                        "pounds": "lb", "lb": "lb", "lbs": "lb"})
    explicita = p.u.notna()
    moda = p[explicita].groupby("subject_id").u.agg(lambda x: x.mode().iloc[0])
    p["u"] = p.u.fillna(p.subject_id.map(moda))
    inferida = ~explicita & p.u.notna()
    # Unidad fiable = explícita o deducida de las demás medidas del paciente (decisión 10).
    p["peso_unidad_fiable"] = (explicita | inferida).astype(int)
    p["u"] = p.u.fillna("kg")   # paciente sin ninguna unidad: se supone kg (el % no cambia)
    p["peso_kg"] = np.where(p.u == "lb", p.Weight * 0.45359237, p.Weight)
    info = {"medidas_peso": len(p), "peso_sin_unidad": int((~explicita).sum()),
            "peso_unidad_inferida": int(inferida.sum()),
            "peso_sin_unidad_en_paciente": int((~explicita & ~inferida).sum())}

    p = (p.rename(columns={"Vital_Signs_Delta": "dia_peso"})
          .groupby(["subject_id", "dia_peso"], as_index=False)
          .agg(peso_kg=("peso_kg", "mean"), peso_unidad_fiable=("peso_unidad_fiable", "min"))
          .sort_values(["subject_id", "dia_peso"]).reset_index(drop=True))

    # Saltos > ±30 % respecto a la última medida aceptada: sospechosos, no se usan.
    w, g = p.peso_kg.to_numpy(), p.subject_id.to_numpy()
    ok = np.zeros(len(p), dtype=bool)
    ref, g_prev = np.nan, None
    for i in range(len(p)):
        if g[i] != g_prev:
            ok[i], ref, g_prev = True, w[i], g[i]
        elif abs(w[i] / ref - 1) <= SALTO_PESO:
            ok[i], ref = True, w[i]
    p["peso_sospechoso"] = ~ok
    info["peso_saltos_sospechosos"] = int((~ok).sum())
    p = p[ok].copy()
    base = p.groupby("subject_id").peso_kg.transform("first")
    p["peso_pct_cambio"] = (p.peso_kg / base - 1) * 100

    # --- altura (solo con unidad explícita) ---
    h = s.dropna(subset=["Height"]).copy()
    h["uh"] = texto(h.Height_Units).map({"centimeters": "cm", "cm": "cm",
                                         "inches": "in", "in": "in"})
    h = h.dropna(subset=["uh"])
    h["altura_cm"] = np.where(h.uh == "in", h.Height * 2.54, h.Height)
    h = h[h.altura_cm.between(120, 220)]
    altura = h.groupby("subject_id").altura_cm.median()

    m = unir_ultimo(v, p, "dia_peso", VENTANA_PESO,
                    ["peso_kg", "peso_pct_cambio", "peso_unidad_fiable"])
    m["peso_dias_desde_medida"] = m.dia - m.dia_peso
    m["altura_cm"] = m.subject_id.map(altura)
    imc = (m.peso_kg / (m.altura_cm / 100) ** 2).where(m.peso_unidad_fiable == 1)
    fuera = imc.notna() & ~imc.between(IMC_MIN, IMC_MAX)
    info["imc_visitas_descartadas"] = int(fuera.sum())
    m["imc"] = imc.where(~fuera)
    return m.drop(columns=["dia_peso"]), info


# --------------------------------------------------------------------------- #
# 4. Variables por paciente (inicio, demografía) y por visita
# --------------------------------------------------------------------------- #
def cargar_paciente():
    sitio_cols = ["Site_of_Onset___Bulbar", "Site_of_Onset___Limb",
                  "Site_of_Onset___Limb_and_Bulbar", "Site_of_Onset___Other",
                  "Site_of_Onset___Spine"]
    h = leer("ALSHISTORY", ["subject_id", "Site_of_Onset", "Onset_Delta"] + sitio_cols)
    h = a_numero(h, ["Onset_Delta"])
    valido = h.Onset_Delta.between(ONSET_MIN, ONSET_MAX)
    onset = h[valido].groupby("subject_id").Onset_Delta.first()   # primera fila válida
    con_onset = set(h.loc[h.Onset_Delta.notna(), "subject_id"])
    info = {"onset_no_plausible": len(con_onset - set(onset.index))}

    sitio = texto(h.Site_of_Onset)
    conocido = sitio.notna() | h[sitio_cols].notna().any(axis=1)
    # "Limb and Bulbar" cuenta como inicio bulbar.
    bulbar = (sitio.isin(["onset: bulbar", "bulbar", "onset: limb and bulbar"]) |
              (h.Site_of_Onset___Bulbar == "1") | (h.Site_of_Onset___Limb_and_Bulbar == "1"))
    h["bulbar"] = bulbar.astype(float).where(conocido)
    ib = h.groupby("subject_id").bulbar.max()
    # Categoría propia para el desconocido (también pacientes sin fila en ALSHISTORY, ver abajo).
    inicio_bulbar = ib.map({1.0: "bulbar", 0.0: "no_bulbar"})

    dm = leer("DEMOGRAPHICS", ["subject_id", "Age", "Sex"])
    dm = a_numero(dm, ["Age"]).drop_duplicates("subject_id").set_index("subject_id")
    sexo = texto(dm.Sex).map({"female": 1.0, "male": 0.0})

    pac = pd.DataFrame({"onset_dia": onset, "inicio_bulbar": inicio_bulbar,
                        "edad": dm.Age, "sexo_mujer": sexo})
    pac.index.name = "subject_id"
    return pac, info


def anadir_grip(v):
    """Fuerza de prensión máxima (kg) como en zhip (libras -> kg, 0-120 kg, media de los intentos
    del día), unida a cada visita con el último valor de los 90 días previos (sin futuro)."""
    g = leer("HANDGRIPSTRENGTH", ["subject_id", "Test_Result", "Test_Unit", "MS_Delta"])
    g = a_numero(g, ["Test_Result", "MS_Delta"]).dropna(subset=["Test_Result", "MS_Delta"])
    lb = texto(g.Test_Unit).isin(["pounds", "lb", "lbs"])
    g["grip_kg"] = np.where(lb, g.Test_Result * 0.45359237, g.Test_Result)
    fuera = ~g.grip_kg.between(GRIP_MIN, GRIP_MAX)
    g = g[~fuera]
    g = (g.rename(columns={"MS_Delta": "dia_grip"})
          .groupby(["subject_id", "dia_grip"], as_index=False).grip_kg.mean())
    info = {"medidas": len(g), "pacientes": g.subject_id.nunique(), "descartadas": int(fuera.sum())}
    m = unir_ultimo(v, g, "dia_grip", VENTANA_GRIP, ["grip_kg"])
    return m.drop(columns=["dia_grip"]), info


def anadir_variables(v, pac):
    v = v.join(pac, on="subject_id")
    v["inicio_bulbar"] = v.inicio_bulbar.fillna("desconocido")
    v["meses_desde_entrada"] = v.dia / DIAS_MES
    v["meses_desde_inicio"] = (v.dia - v.onset_dia) / DIAS_MES
    v["dfs"] = ((48 - v.ALSFRS_R_Total) / v.meses_desde_inicio).where(v.meses_desde_inicio > 0)
    v = v.sort_values(["subject_id", "dia"]).reset_index(drop=True)
    v["pend_bulbar"] = pendiente_ventana(v, "dia", "bulbar", v)
    # Modelo final (idea de zhip, con nuestras reglas): pendiente respiratoria (R1+R2+R3) con las
    # visitas de los últimos 3 meses (incluida la actual), >= 2 medidas y >= 30 días.
    v["pend_resp_3m"] = pendiente_ventana(v, "dia", "respiratoria", v, ventana=VENTANA_PEND_RESP)

    for c in ["bulbar", "respiratoria", "vc", "pend_vc", "peso_pct_cambio", "imc",
              "dfs", "pend_bulbar", "meses_desde_inicio", "edad", "sexo_mujer",
              "ALSFRS_R_Total", "pend_resp_3m", "grip_kg"]:
        v[f"{c}_ausente"] = v[c].isna().astype(int)
    return v


# --------------------------------------------------------------------------- #
# 5. Eventos por paciente
# --------------------------------------------------------------------------- #
def construir_eventos(v):
    g = v.groupby("subject_id")
    ev = pd.DataFrame({"n_visitas": g.size(), "dia_primera_visita": g.dia.min(),
                       "dia_ultima_visita": g.dia.max(),
                       "tiene_alsfrs_r": g.es_alsfrs_r.max()})

    for evt, nombre in [("evt_gastro", "gastro"), ("evt_vni", "vni")]:
        pr = v[v[evt] == 1].groupby("subject_id").agg(
            dia=("dia", "first"), previa=("dia_visita_previa", "first"))
        ev[f"dia_{nombre}"] = pr.dia
        ev[f"dia_previa_{nombre}"] = pr.previa
    ev["gastro_vni_misma_visita"] = (ev.dia_gastro == ev.dia_vni).astype(int)

    d = leer("DEATHDATA")
    d = a_numero(d, ["Death_Days"])
    d = d[texto(d.Subject_Died) == "yes"].dropna(subset=["Death_Days"])
    ev["dia_muerte"] = d.groupby("subject_id").Death_Days.min()

    # Primer evento (decisiones 7 y 9)
    t_alsfrs = ev[["dia_gastro", "dia_vni"]].min(axis=1)
    muerte_ok = ev.dia_muerte.notna() & (ev.dia_muerte <= ev.dia_ultima_visita + DIAS_MES)
    cat = np.select(
        [t_alsfrs.notna() & (ev.dia_gastro == ev.dia_vni),
         t_alsfrs.notna() & (ev.dia_gastro == t_alsfrs),
         t_alsfrs.notna() & (ev.dia_vni == t_alsfrs),
         t_alsfrs.isna() & muerte_ok],
        ["ambos", "solo_gastrostomia", "solo_vni", "muerte"], default="censurado")
    ev["primer_evento"] = cat
    ev["primer_evento_cod"] = ev.primer_evento.map(
        {"censurado": 0, "solo_gastrostomia": 1, "solo_vni": 2, "ambos": 3, "muerte": 4})
    # Intervalo (censura por intervalos): (dia_inicio_intervalo, dia_evento]
    ev["dia_evento"] = np.select(
        [cat == "solo_vni", np.isin(cat, ["ambos", "solo_gastrostomia"]), cat == "muerte"],
        [ev.dia_vni, ev.dia_gastro, ev.dia_muerte], default=ev.dia_ultima_visita)
    ev["dia_inicio_intervalo"] = np.select(
        [cat == "solo_vni", np.isin(cat, ["ambos", "solo_gastrostomia"]), cat == "muerte"],
        [ev.dia_previa_vni, ev.dia_previa_gastro, ev.dia_ultima_visita], default=np.nan)
    ev["muerte_antes_ultima_visita"] = (cat == "muerte") & (ev.dia_muerte < ev.dia_ultima_visita)

    # Sensibilidad solo gastrostomía (todos los pacientes; VNI no se considera)
    muerte_ok_s = ev.dia_muerte.notna() & (ev.dia_muerte <= ev.dia_ultima_visita + DIAS_MES)
    ev["sens_evento"] = np.select([ev.dia_gastro.notna(), muerte_ok_s],
                                  ["gastrostomia", "muerte"], default="censurado")
    ev["sens_dia_evento"] = np.select(
        [ev.sens_evento == "gastrostomia", ev.sens_evento == "muerte"],
        [ev.dia_gastro, ev.dia_muerte], default=ev.dia_ultima_visita)

    # Exclusiones (decisión 8) en la muestra principal
    ev["excl_una_visita"] = ev.n_visitas < 2
    ev["excl_evento_primera_visita"] = ~ev.excl_una_visita & (
        (ev.dia_gastro == ev.dia_primera_visita) | (ev.dia_vni == ev.dia_primera_visita))
    ev["muestra_principal"] = (~(ev.excl_una_visita | ev.excl_evento_primera_visita) &
                               (ev.tiene_alsfrs_r == 1))
    # Sensibilidad: solo se excluye gastrostomía en la primera visita; VNI basal es variable.
    # vni_basal = NaN cuando no se puede observar (primera visita sin R_3).
    ev["excl_sens_gastro_primera_visita"] = (~ev.excl_una_visita &
                                             (ev.dia_gastro == ev.dia_primera_visita))
    ev["muestra_sensibilidad"] = ~(ev.excl_una_visita | ev.excl_sens_gastro_primera_visita)
    primera = v.sort_values(["subject_id", "dia"]).drop_duplicates("subject_id")
    r3_basal = primera.set_index("subject_id").R_3_Respiratory_Insufficiency
    ev["vni_basal_observada"] = r3_basal.notna().astype(int)
    ev["vni_basal"] = (r3_basal <= 3).astype(float).where(r3_basal.notna())
    ev["incluido"] = ev.muestra_principal | ev.muestra_sensibilidad
    return ev.reset_index()


# --------------------------------------------------------------------------- #
# 6. Diagrama de flujo TRIPOD
# --------------------------------------------------------------------------- #
def flujo(ev, info_als):
    r, nr = ev[ev.tiene_alsfrs_r == 1], ev[ev.tiene_alsfrs_r == 0]
    rR = (len(r), int(r.excl_una_visita.sum()), int(r.excl_evento_primera_visita.sum()),
          r[r.muestra_principal])
    rT = (len(ev), int(ev.excl_una_visita.sum()), int(ev.excl_sens_gastro_primera_visita.sum()),
          ev[ev.muestra_sensibilidad])
    cats = ["solo_gastrostomia", "solo_vni", "ambos", "muerte", "censurado"]
    cnt = rR[3].primer_evento.value_counts().reindex(cats, fill_value=0)
    sens = rT[3].sens_evento.value_counts().reindex(["gastrostomia", "muerte", "censurado"],
                                                    fill_value=0)
    txt = f"""# Diagrama de flujo de pacientes (TRIPOD)

Generado por `src/01_preparar_datos.py`. Fuente: PRO-ACT (`F_PROACT_ALSFRS.csv`).

```
Registros ALSFRS: {info_als['registros']:,}  ({info_als['registros_sin_delta']} sin ALSFRS_Delta, descartados)
Pacientes con >= 1 visita ALSFRS: {len(ev):,}
│
├── Sin ningún ítem ALSFRS-R (R1-R3): {len(nr):,}  → solo análisis de sensibilidad
│
└── Con ALSFRS-R: {rR[0]:,}
    ├── Excluidos: una sola visita: {rR[1]:,}
    ├── Excluidos: gastrostomía o VNI en la primera visita: {rR[2]:,}
    │
    └── MUESTRA PRINCIPAL: {len(rR[3]):,} pacientes, {int(rR[3].n_visitas.sum()):,} visitas
        Primer evento:
          solo gastrostomía ..... {cnt['solo_gastrostomia']:,}
          solo VNI .............. {cnt['solo_vni']:,}
          ambos (misma visita) .. {cnt['ambos']:,}
          muerte ................ {cnt['muerte']:,}
          censurados ............ {cnt['censurado']:,}

Sensibilidad (solo gastrostomía, todos los pacientes): {rT[0]:,}
    ├── Excluidos: una sola visita: {rT[1]:,}
    ├── Excluidos: gastrostomía en la primera visita: {rT[2]:,}
    └── Incluidos: {len(rT[3]):,} pacientes ({int(rT[3].vni_basal.sum()):,} con VNI basal; {int((rT[3].vni_basal_observada == 0).sum()):,} con VNI basal no observable)
        gastrostomía {sens['gastrostomia']:,} · muerte {sens['muerte']:,} · censurados {sens['censurado']:,}
```

Notas:
- Gastrostomía: Q3_Swallowing <= 1 o Q5b informado. VNI: R_3 <= 3. Son tratamientos
  recibidos, no necesidad clínica.
- Muerte cuenta como evento solo si ocurre <= 1 mes (30,44 días) después de la última visita
  ALSFRS sin gastrostomía/VNI previa; si no, el paciente se censura en la última visita.
- Gastrostomía y VNI en la misma visita = categoría "ambos".
"""
    return txt, cnt


# --------------------------------------------------------------------------- #
# 7. Validación de la etiqueta de gastrostomía
# --------------------------------------------------------------------------- #
def validar_gastrostomia(ev, v):
    ae = leer("ADVERSEEVENTS", ["subject_id", "Lowest_Level_Term", "Preferred_Term",
                                "Start_Date_Delta", "End_Date_Delta"])
    ae = a_numero(ae, ["Start_Date_Delta", "End_Date_Delta"])
    llt, pt = texto(ae.Lowest_Level_Term), texto(ae.Preferred_Term)
    patron = "gastrost|peg|feeding tube|jejunost"
    variantes = pd.concat([
        ae.loc[llt.str.contains(patron, na=False), "Lowest_Level_Term"]
          .value_counts().rename("Lowest_Level_Term"),
        ae.loc[pt.str.contains(patron, na=False), "Preferred_Term"]
          .value_counts().rename("Preferred_Term")], axis=1).fillna(0).astype(int)

    ultima = ev.set_index("subject_id")
    resultados = {}
    for nombre, terminos in [("estricta", GASTRO_ESTRICTA), ("amplia", GASTRO_AMPLIA)]:
        sel = ae[llt.isin(terminos) | pt.isin(terminos)]
        n_reg, n_pac = len(sel), sel.subject_id.nunique()
        n_sin_t = int(sel.Start_Date_Delta.isna().sum())
        t = sel.dropna(subset=["Start_Date_Delta"]).groupby("subject_id").Start_Date_Delta.min()
        t = t[t.index.isin(ultima.index)]           # pacientes con visitas ALSFRS
        df = pd.DataFrame({"dia_ae": t}).join(ultima[["dia_gastro", "dia_ultima_visita",
                                                      "muestra_principal"]])
        df["detectado"] = df.dia_gastro.notna()
        df["desfase"] = df.dia_gastro - df.dia_ae    # >0: la regla lo detecta después
        df["visita_posterior"] = df.dia_ultima_visita >= df.dia_ae
        det = df[df.detectado]
        resultados[nombre] = dict(
            registros=n_reg, pacientes=n_pac, registros_sin_tiempo=n_sin_t,
            pacientes_validables=len(df),
            detectados=int(df.detectado.sum()),
            pct=100 * df.detectado.mean() if len(df) else np.nan,
            con_visita_posterior=int(df.visita_posterior.sum()),
            pct_con_visita_posterior=(100 * df.loc[df.visita_posterior, "detectado"].mean()
                                      if df.visita_posterior.any() else np.nan),
            antes=int((det.desfase < 0).sum()), mismo=int((det.desfase == 0).sum()),
            despues=int((det.desfase > 0).sum()),
            desfase=det.desfase, principal=int(df.muestra_principal.sum()))
    positivos_regla = int(ev.dia_gastro.notna().sum())
    return resultados, variantes, positivos_regla


def texto_validacion(res, variantes, positivos_regla):
    def bloque(nombre, r):
        d = r["desfase"]
        med = f"{d.median():.0f}" if len(d) else "NA"
        rango = f"{d.min():.0f} a {d.max():.0f}" if len(d) else "NA"
        iqr = f"{d.quantile(.25):.0f} a {d.quantile(.75):.0f}" if len(d) else "NA"
        return f"""### Definición {nombre}
- Registros en eventos adversos: {r['registros']} ({r['registros_sin_tiempo']} sin `Start_Date_Delta`), {r['pacientes']} pacientes.
- Pacientes validables (con tiempo y con visitas ALSFRS): **{r['pacientes_validables']}** (de ellos {r['principal']} en la muestra principal).
- Detectados por la regla del ALSFRS en algún momento: **{r['detectados']} ({r['pct']:.1f} %)**.
- Con alguna visita ALSFRS el día de la inserción o después: {r['con_visita_posterior']}; detectados entre ellos: {r['pct_con_visita_posterior']:.1f} %.
- Desfase (día de la regla − día del evento adverso), en detectados: mediana **{med} días** (P25–P75 {iqr}; rango {rango}).
- La regla detecta la gastrostomía **antes** del registro: {r['antes']}; **el mismo día**: {r['mismo']}; **después**: {r['despues']}.
"""
    vt = "\n".join(f"| {i} | {row.Lowest_Level_Term} | {row.Preferred_Term} |"
                   for i, row in variantes.iterrows())
    return f"""# Validación de la etiqueta de gastrostomía (decisión 12)

Generado por `src/01_preparar_datos.py`.

**Etiqueta evaluada** (slides del reto): primera visita ALSFRS con Q3_Swallowing <= 1 o
Q5b_Cutting_with_Gastrostomy informado. **Referencia**: `F_PROACT_ADVERSEEVENTS.csv`; el tiempo
está en `Start_Date_Delta` (días desde la entrada). Se busca en `Lowest_Level_Term` y en
`Preferred_Term`, sin distinguir mayúsculas. Se usa el primer registro por paciente.

Ojo: el registro de eventos adversos es incompleto (que no haya fila no significa que no haya
gastrostomía), así que esto mide la *sensibilidad* de la regla y su desfase temporal, no la
especificidad. La regla marca {positivos_regla} pacientes en total, muchos más que los que tienen
un registro de evento adverso.

Una regla positiva *antes* del registro puede deberse a Q3 <= 1 (disfagia grave) antes de la
colocación del tubo: la regla mezcla "necesidad" y "tubo colocado".

{bloque('estricta: "Gastrostomy tube insertion"', res['estricta'])}
{bloque('amplia: + "Gastrostomy", "Percutaneous endoscopic gastrostomy", "Feeding tube insertion", "Jejunostomy", "Jejunostomy tube insertion", "Gastrojejunostomy"', res['amplia'])}
### Variantes de texto encontradas (nº de registros)
| Término | Lowest_Level_Term | Preferred_Term |
|---|---|---|
{vt}

Las complicaciones ("site complication", "failure", "dislodgment", granuloma...) no se cuentan
como inserción.
"""


# --------------------------------------------------------------------------- #
# Principal
# --------------------------------------------------------------------------- #
def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    print(f"Datos: {DATOS.resolve()}")

    v, info_als = cargar_alsfrs()
    print(f"ALSFRS: {info_als['registros']:,} registros, {info_als['pacientes_registros']:,} "
          f"pacientes -> {len(v):,} visitas únicas "
          f"({info_als['dias_con_duplicados']:,} días con registros duplicados agregados)")
    v, info_vc = anadir_vc(v)
    v, info_peso = anadir_peso(v)
    v, info_grip = anadir_grip(v)
    print(f"Fuerza de prensión: {info_grip['medidas']:,} medidas-día de {info_grip['pacientes']:,} "
          f"pacientes ({info_grip['descartadas']:,} valores fuera de {GRIP_MIN}-{GRIP_MAX} kg)")
    pac, info_pac = cargar_paciente()
    v = anadir_variables(v, pac)
    print(f"Peso: {info_peso['medidas_peso']:,} medidas; sin unidad {info_peso['peso_sin_unidad']:,} "
          f"(deducida del paciente {info_peso['peso_unidad_inferida']:,}, se supone kg "
          f"{info_peso['peso_sin_unidad_en_paciente']:,}); saltos >±30 % descartados "
          f"{info_peso['peso_saltos_sospechosos']:,}")
    print(f"Onset_Delta no plausible (> 0 o < -3650): {info_pac['onset_no_plausible']:,} pacientes")
    print(f"Capacidad vital fuera de {VC_MIN}-{VC_MAX} %: {info_vc['vc_ensayos_descartados']:,} "
          f"valores de ensayo descartados ({info_vc['vc_medidas_perdidas']:,} medidas quedan sin "
          f"ningún ensayo válido)")
    print(f"IMC fuera de {IMC_MIN}-{IMC_MAX}: {info_peso['imc_visitas_descartadas']:,} visitas "
          f"con IMC -> NaN")

    ev = construir_eventos(v)
    txt_flujo, cnt = flujo(ev, info_als)
    print("\n" + txt_flujo)
    (DOCS / "flujo_pacientes.md").write_text(txt_flujo, encoding="utf-8")

    res, variantes, positivos = validar_gastrostomia(ev, v)
    (DOCS / "validacion_etiqueta_gastrostomia.md").write_text(
        texto_validacion(res, variantes, positivos), encoding="utf-8")

    # Guardar (visitas solo de pacientes incluidos; eventos de todos)
    incl = ev.loc[ev.incluido, ["subject_id", "muestra_principal", "muestra_sensibilidad",
                                "vni_basal", "vni_basal_observada"]]
    vis = v.merge(incl, on="subject_id", how="inner")
    vis.to_parquet(SALIDA / "visitas.parquet", index=False)
    ev.to_parquet(SALIDA / "eventos.parquet", index=False)

    # ---------------- Resumen final ----------------
    vp = vis[vis.muestra_principal]
    evp = ev[ev.muestra_principal]
    print("=" * 70)
    print("RESUMEN (muestra principal: pacientes con ALSFRS-R)")
    vs = vis[vis.muestra_sensibilidad]
    print(f"Pacientes: {len(evp):,} | visitas: {len(vp):,}   "
          f"(sensibilidad solo gastrostomía: {int(ev.muestra_sensibilidad.sum()):,} pacientes, "
          f"{len(vs):,} visitas, {int(ev.loc[ev.muestra_sensibilidad, 'vni_basal'].sum()):,} "
          f"con vni_basal = 1)")
    print("Primer evento:")
    for k, n in cnt.items():
        print(f"  {k:<18} {n:>6,}  ({100 * n / len(evp):.1f} %)")
    print(f"  (muertes contadas con Death_Days < última visita: "
          f"{int(evp.muerte_antes_ultima_visita.sum())})")
    print(f"Visitas sin capacidad vital en los últimos {VENTANA_VC} días: "
          f"{100 * vp.vc.isna().mean():.1f} %  (FVC {100 * (vp.vc_tipo == 'FVC').mean():.1f} %, "
          f"SVC {100 * (vp.vc_tipo == 'SVC').mean():.1f} %)")
    print(f"Visitas sin peso en los últimos {VENTANA_PESO} días: "
          f"{100 * vp.peso_pct_cambio.isna().mean():.1f} %")
    print("Ausentes en otras variables (muestra principal): " + ", ".join(
        f"{c} {100 * vp[c].isna().mean():.0f} %" for c in
        ["bulbar", "respiratoria", "dfs", "pend_bulbar", "pend_vc", "imc",
         "meses_desde_inicio", "edad", "sexo_mujer"]))
    print("Inicio (pacientes, muestra principal): " + ", ".join(
        f"{k} {n:,}" for k, n in
        vp.drop_duplicates("subject_id").inicio_bulbar.value_counts().items()))
    print("\nValidación de la etiqueta de gastrostomía (Gastrostomy tube insertion):")
    for nombre in ["estricta", "amplia"]:
        r = res[nombre]
        print(f"  [{nombre}] {r['pacientes_validables']} pacientes validables; detectados "
              f"{r['detectados']} ({r['pct']:.1f} %); con visita posterior: "
              f"{r['pct_con_visita_posterior']:.1f} %")
        print(f"     desfase (regla − EA, días): {describir(r['desfase'])}")
        print(f"     antes {r['antes']} · mismo día {r['mismo']} · después {r['despues']}")
    print(f"\nGuardado: {SALIDA / 'visitas.parquet'}, {SALIDA / 'eventos.parquet'}")
    print(f"Docs: {DOCS / 'flujo_pacientes.md'}, {DOCS / 'validacion_etiqueta_gastrostomia.md'}")


if __name__ == "__main__":
    main()

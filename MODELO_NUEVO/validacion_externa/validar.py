#!/usr/bin/env python3
"""
validar.py — Validación externa federada del modelo final (ELA: gastrostomía, VNI y muerte).

Se ejecuta EN EL CENTRO que tiene los datos (p. ej., IDIBELL con ASSESS ALL ALS). Lee un CSV con
el formato de README.md, aplica el modelo con el motor de referencia (src/motor_web.py, idéntico
al de la web) y escribe SOLO métricas agregadas: AUC, calibración por grupos de riesgo e
incidencia predicha/observada. Suprime cualquier cifra calculada sobre menos de 20 personas
(o con menos de 20 casos o controles). No escribe ningún dato por paciente.

Uso:
    python validar.py datos.csv --salida resultados/ [--landmark primera|todas]

Requisitos: Python 3.10+, numpy, pandas (lifelines opcional, recomendado para igualar la evaluación interna). Usa ../src/motor_web.py, ../app/motor.py y
../results/modelo_coeficientes.json (o --modelo).
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ / "src"))
import motor_web as mw  # noqa: E402
import perfil_centro as pc  # noqa: E402
WEB_MODELO = RAIZ / "web/model/modelo_web.json"

N_MIN = 20
HORIZONTES = (6, 12)
CAUSAS = {"solo_gastrostomia": [1], "solo_vni": [2], "ambos": [3], "muerte": [4],
          "respiracion_antes_o_a_la_vez": [2, 3]}
ITEMS = mw.PARAMETROS["alsfrs"]["items"]
COLUMNAS_OBLIGATORIAS = ["id", "dia", "edad", "sexo", "inicio"]


# --------------------------------------------------------------------------- #
# Lectura
# --------------------------------------------------------------------------- #
def _num(v):
    try:
        f = float(v)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def _bool(v):
    return str(v).strip().lower() in ("1", "true", "si", "sí", "yes")


def leer_pacientes(ruta):
    df = pd.read_csv(ruta, dtype=str)
    falta = [c for c in COLUMNAS_OBLIGATORIAS if c not in df.columns]
    if falta:
        raise SystemExit(f"Faltan columnas obligatorias: {falta}. Ver README.md.")
    pacientes = []
    for pid, g in df.groupby("id", sort=False):
        g = g.copy()
        g["_dia"] = g.dia.map(_num)
        g = g.sort_values("_dia")
        primera = g.iloc[0]
        regs = []
        for _, r in g.iterrows():
            reg = {"dia": r["_dia"]}
            items = {q: _num(r.get(q)) for q in ITEMS if q in g.columns}
            if any(v is not None for v in items.values()):
                reg["items"] = items
            for k in ("bulbar", "respiratoria", "total"):
                if k in g.columns and _num(r.get(k)) is not None:
                    reg[k] = _num(r.get(k))
            for k in ("gastrostomia", "vni", "autoinforme"):
                if k in g.columns and _bool(r.get(k)):
                    reg[k] = True
            if "vc" in g.columns and _num(r.get("vc")) is not None:
                reg["vc"], reg["vc_tipo"] = _num(r.get("vc")), str(r.get("vc_tipo") or "").strip().upper() or None
            if "peso" in g.columns and _num(r.get("peso")) is not None:
                reg["peso"] = _num(r.get("peso"))
                reg["peso_unidad"] = (str(r.get("peso_unidad")).strip().lower()
                                      if pd.notna(r.get("peso_unidad")) else None)
            regs.append(reg)
        sexo = str(primera.get("sexo") or "").strip().lower() or None
        inicio = str(primera.get("inicio") or "").strip().lower() or "desconocido"
        desen = {k: _num(primera.get(k)) for k in ("dia_muerte", "dia_gastrostomia_dispositivo",
                                                    "dia_vni_dispositivo") if k in g.columns}
        pacientes.append({"edad": _num(primera.get("edad")), "sexo": sexo if sexo in ("mujer", "hombre") else None,
                          "inicio": inicio if inicio in ("bulbar", "no_bulbar", "desconocido") else "desconocido",
                          "meses_inicio_primera": _num(primera.get("meses_inicio_primera")),
                          "registros": regs, "desenlaces": desen})
    return pacientes


# --------------------------------------------------------------------------- #
# Etiquetas (las mismas reglas que el entrenamiento)
# --------------------------------------------------------------------------- #
def primer_evento(der, desen, t0, etiqueta):
    """Primer evento tras t0: (código, s_evento en meses). 'alsfrs' = regla del ALSFRS-R (como el
    entrenamiento); 'dispositivos' = fechas de dispositivos (ASSESS Key Devices)."""
    dm = mw.DIAS_MES
    ultima = max(d["dia"] for d in der)
    if etiqueta == "alsfrs":
        for d in der:
            if d["dia"] <= t0:
                continue
            g, v = d["visita"]["evt_gastro"], d["visita"]["evt_vni"]
            if g or v:
                cod = 3 if (g and v) else (1 if g else 2)
                return cod, math.ceil((d["dia"] - t0) / dm)
    else:
        dg, dv = desen.get("dia_gastrostomia_dispositivo"), desen.get("dia_vni_dispositivo")
        cand = [(x, c) for x, c in ((dg, 1), (dv, 2)) if x is not None and x > t0]
        if cand:
            dia = min(x for x, _ in cand)
            cods = {c for x, c in cand if x == dia}
            return (3 if cods == {1, 2} else cods.pop()), math.ceil((dia - t0) / dm)
    muerte = desen.get("dia_muerte")
    if muerte is not None and t0 < muerte <= ultima + dm:     # decisión 7
        return 4, math.ceil((muerte - t0) / dm)
    return 0, math.ceil((ultima - t0) / dm)                   # censura en la última visita


# --------------------------------------------------------------------------- #
# Métricas (sin dependencias externas)
# --------------------------------------------------------------------------- #
def auc(y, s):
    y = np.asarray(y, bool); s = np.asarray(s, float)
    n1, n0 = y.sum(), (~y).sum()
    _, inv, cnt = np.unique(s, return_inverse=True, return_counts=True)
    rk = (np.cumsum(cnt) - (cnt - 1) / 2)[inv]               # rangos medios en empates, O(n log n)
    return float((rk[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def _aj_lifelines(T, E, cods, H):
    """Misma función que la evaluación interna (03_modelo_landmark -> 03_modelo_multinomial.aj_cif):
    lifelines AalenJohansenFitter con desempate por jitter (semilla 42)."""
    import warnings
    from lifelines import AalenJohansenFitter
    E2 = np.where(np.isin(E, cods), 9, E)
    if (E2 == 9).sum() == 0:
        return 0.0
    f = AalenJohansenFitter(calculate_variance=False, seed=42)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f.fit(T, E2, event_of_interest=9)
    cd = f.cumulative_density_.iloc[:, 0]
    cd = cd[cd.index <= H]
    return float(cd.iloc[-1]) if len(cd) else 0.0


try:
    import lifelines  # noqa: F401
    METODO_AJ = "lifelines (igual que la evaluación interna)"
except ImportError:
    METODO_AJ = "numpy (convención clásica: censurados en t en riesgo en t; puede diferir ~1-2 pp con empates)"


def aalen_johansen(T, E, cods, H):
    """Incidencia acumulada de las causas `cods` a H meses. Usa lifelines si está instalado (igual
    que la evaluación interna); si no, la implementación numpy de abajo."""
    if METODO_AJ.startswith("lifelines"):
        return _aj_lifelines(np.asarray(T), np.asarray(E), cods, H)
    return aalen_johansen_numpy(T, E, cods, H)


def aalen_johansen_numpy(T, E, cods, H):
    """Incidencia acumulada de las causas `cods` a H meses (tiempos discretos en meses)."""
    T, E = np.asarray(T), np.asarray(E)
    S, cif = 1.0, 0.0
    for t in sorted(set(T[T <= H])):
        n = (T >= t).sum()
        if n == 0:
            break
        d_c = ((T == t) & np.isin(E, cods)).sum()
        d = ((T == t) & (E > 0)).sum()
        cif += S * d_c / n
        S *= 1 - d / n
    return float(cif)


def metricas(L, n_boot=200, seed=42):
    rng = np.random.default_rng(seed)
    T, E = np.array([x["s"] for x in L]), np.array([x["cod"] for x in L])
    out = []
    for H in HORIZONTES:
        for causa, cods in CAUSAS.items():
            p = np.array([sum(x["cif"][H - 1][c - 1] for c in cods) for x in L])
            ev = (E > 0) & (T <= H)
            caso = ev & np.isin(E, cods)
            ctrl = ~caso & (ev | (T >= H))
            m = caso | ctrl
            fila = {"H": H, "causa": causa, "n": int(len(L)),
                    "predicho_medio": float(p.mean()), "observado_aalen_johansen": aalen_johansen(T, E, cods, H)}
            fila["observado_menos_predicho_pp"] = 100 * (fila["observado_aalen_johansen"] - fila["predicho_medio"])
            if caso.sum() >= N_MIN and ctrl.sum() >= N_MIN:
                y, s = caso[m], p[m]
                a = auc(y, s)
                bs = []
                for _ in range(n_boot):
                    i = rng.integers(0, len(y), len(y))
                    if y[i].sum() and (~y[i]).sum():
                        bs.append(auc(y[i], s[i]))
                fila.update(casos=int(caso.sum()), controles=int(ctrl.sum()), AUC=a,
                            AUC_IC95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))])
            else:
                fila.update(casos="<20", controles="<20" if ctrl.sum() < N_MIN else int(ctrl.sum()),
                            AUC=None, nota="suprimido: < 20 casos o controles")
            # Calibración por grupos de riesgo (deciles si cada uno tiene >= 20; si no, quintiles)
            for k in (10, 5):
                if len(L) // k >= N_MIN:
                    grupo = pd.qcut(pd.Series(p).rank(method="first"), k, labels=False).to_numpy()
                    fila["calibracion"] = [{"grupo": int(g + 1), "n": int((grupo == g).sum()),
                                            "predicho": float(p[grupo == g].mean()),
                                            "observado": aalen_johansen(T[grupo == g], E[grupo == g], cods, H)}
                                           for g in range(k)]
                    break
            out.append(fila)
    return out


# --------------------------------------------------------------------------- #
# Recalibración del intercepto (un desplazamiento δ_k por causa, sumado a β0_k = coef. de 'const')
# --------------------------------------------------------------------------- #
CATS = ["solo_gastrostomia", "solo_vni", "ambos", "muerte"]
H_RECAL = 12


def disenos(xs, modelo):
    """Vectores de diseño (n, 12, p) calculados una sola vez (motor de la web)."""
    return np.array([[mw.motor.vector_diseno(x, modelo, s) for s in range(1, mw.HMAX + 1)] for x in xs])


def cif_desde(D, beta):
    """CIF (n, 12, 4) para unos coeficientes beta (p, 4); mismo cálculo que motor_web.predecir."""
    eta = D @ beta
    m = np.maximum(0.0, eta.max(axis=2, keepdims=True))
    z = np.exp(np.concatenate([np.zeros(eta.shape[:2] + (1,)), eta], axis=2) - m)
    p = z / z.sum(axis=2, keepdims=True)
    S = np.cumprod(p[:, :, 0], axis=1)
    S_prev = np.concatenate([np.ones((len(D), 1)), S[:, :-1]], axis=1)
    return np.cumsum(S_prev[:, :, None] * p[:, :, 1:], axis=1)


def recalibrar(D, beta, i_const, T, E, max_iter=200, tol=1e-10):
    """δ (4) tal que la incidencia predicha media a 12 m = observada (Aalen-Johansen) en cada
    causa con >= 20 casos (las demás, δ = 0). Iteración δ_k += log(obs_k / pred_k)."""
    T, E = np.asarray(T), np.asarray(E)
    obs = np.array([aalen_johansen(T, E, [k + 1], H_RECAL) for k in range(4)])
    casos = np.array([((E == k + 1) & (T <= H_RECAL)).sum() for k in range(4)])
    act = [k for k in range(4) if casos[k] >= N_MIN and obs[k] > 0]
    delta = np.zeros(4)
    for it in range(max_iter):
        b = beta.copy(); b[i_const] += delta
        pred = cif_desde(D, b)[:, H_RECAL - 1].mean(axis=0)
        paso = np.zeros(4)
        paso[act] = np.log(obs[act] / pred[act])
        delta += paso
        if np.abs(paso).max() < tol:
            break
    return delta, [CATS[k] for k in act], it + 1


def resumen_calibracion(met):
    """Predicho, observado, diferencia (pp) y error por grupos de riesgo, por horizonte y causa."""
    out = []
    for f in met:
        cal = f.get("calibracion") or []
        out.append({"H": f["H"], "causa": f["causa"], "predicho": f["predicho_medio"],
                    "observado": f["observado_aalen_johansen"],
                    "predicho_menos_observado_pp": 100 * (f["predicho_medio"] - f["observado_aalen_johansen"]),
                    "error_calibracion_grupos_pp": (100 * float(np.mean([abs(g["predicho"] - g["observado"]) for g in cal]))
                                                    if cal else None),
                    "AUC": f["AUC"]})
    return out


def con_cif(L, cif):
    return [{**x, "cif": cif[i].tolist()} for i, x in enumerate(L)]


def bloque_recalibracion(L, modelo):
    """Recalibración en la muestra y con validación cruzada en 2 mitades por paciente."""
    D = disenos([x["x"] for x in L], modelo)
    beta = mw.motor._beta(modelo)
    i_const = modelo["variables"].index("const")
    T, E = np.array([x["s"] for x in L]), np.array([x["cod"] for x in L])
    cif0 = cif_desde(D, beta)
    assert np.abs(cif0 - np.array([x["cif"] for x in L])).max() < 1e-12, "cif_desde != motor_web"
    delta, act, it = recalibrar(D, beta, i_const, T, E)
    b = beta.copy(); b[i_const] += delta
    cif_en = cif_desde(D, b)
    # Validación cruzada: se estima δ en una mitad de pacientes y se aplica a la otra
    pids = np.array([x["pid"] for x in L])
    u = np.unique(pids)
    mitad = dict(zip(np.random.default_rng(42).permutation(u), np.arange(len(u)) % 2))
    f = np.array([mitad[p_] for p_ in pids])
    cif_cv = np.zeros_like(cif0)
    deltas_cv = []
    for k in (0, 1):
        tr, te = f != k, f == k
        d_k, _, _ = recalibrar(D[tr], beta, i_const, T[tr], E[tr])
        deltas_cv.append(dict(zip(CATS, d_k.tolist())))
        bk = beta.copy(); bk[i_const] += d_k
        cif_cv[te] = cif_desde(D[te], bk)
    return {
        "delta_intercepto": dict(zip(CATS, delta.tolist())),
        "como_aplicarlo": "sumar delta_intercepto[k] al coeficiente 'const' de la categoría k "
                          "(modelo_coeficientes.json -> coeficientes[k]['const'])",
        "causas_recalibradas": act, "iteraciones": it, "horizonte_ajuste_meses": H_RECAL,
        "nota": "δ iguala la incidencia predicha media y la observada (Aalen-Johansen) a 12 meses; "
                "causas con < 20 casos no se recalibran (δ = 0). 'en_muestra' es optimista; "
                "'validacion_cruzada_2_mitades' estima δ en una mitad de pacientes y evalúa en la otra.",
        "delta_por_mitad": deltas_cv,
        "antes": resumen_calibracion(metricas(L)),
        "despues_en_muestra": resumen_calibracion(metricas(con_cif(L, cif_en))),
        "despues_validacion_cruzada_2_mitades": resumen_calibracion(metricas(con_cif(L, cif_cv))),
    }


def perfil_desde(L, rc, modelo, a):
    """Perfil de centro (MODEL_SPEC §17) con el δ estimado en todos los pacientes del centro."""
    if not WEB_MODELO.exists():
        print("AVISO: no se encuentra web/model/modelo_web.json: no se escribe perfil_centro.json")
        return None
    web = json.loads(WEB_MODELO.read_text(encoding="utf-8"))
    for c in CATS:                      # el perfil solo vale para ESTOS coeficientes
        for v in modelo["variables"]:
            assert abs(web["coeficientes"][c][v] - modelo["coeficientes"][c][v]) < 1e-12, \
                "los coeficientes usados no son los de modelo_web.json"
    sha = (WEB_MODELO.parent / "modelo_web.json.sha256").read_text(encoding="ascii").split()[0]
    T, E = np.array([x["s"] for x in L]), np.array([x["cod"] for x in L])
    eventos = {c: int(((E == k + 1) & (T <= H_RECAL)).sum()) for k, c in enumerate(CATS)}
    n_pac = len({x["pid"] for x in L})
    return pc.crear_perfil(a.nombre_centro, rc["delta_intercepto"], rc["causas_recalibradas"], n_pac,
                           eventos, {k: rc[k] for k in ("antes", "despues_en_muestra",
                                                         "despues_validacion_cruzada_2_mitades")},
                           sha, a.etiqueta_perfil)


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Validación externa federada (solo métricas agregadas).")
    ap.add_argument("csv")
    ap.add_argument("--salida", default="resultados_validacion")
    ap.add_argument("--landmark", choices=["primera", "todas"], default="primera")
    ap.add_argument("--etiqueta", choices=["alsfrs", "dispositivos"], default="alsfrs",
                    help="cómo se definen gastrostomía y VNI (alsfrs = como el entrenamiento)")
    ap.add_argument("--modelo", default=str(RAIZ / "results/modelo_coeficientes.json"))
    ap.add_argument("--sin-recalibrar", action="store_true", help="no estimar la recalibración del intercepto")
    ap.add_argument("--nombre-centro", default="centro sin nombre")
    ap.add_argument("--etiqueta-perfil", default="datos reales del centro (agregados)",
                    help="texto descriptivo del perfil (p. ej. 'ejemplo sintético, no es un centro real')")
    a = ap.parse_args()
    modelo = json.load(open(a.modelo, encoding="utf-8"))
    pacientes = leer_pacientes(a.csv)
    excl = {"menos_de_2_visitas": 0, "no_aplica_en_la_primera_visita": 0}
    L = []
    for pid, p in enumerate(pacientes):
        der = mw.derivar(p)
        if len(der) < 2:
            excl["menos_de_2_visitas"] += 1
            continue
        if not der[0]["aplica"]:
            excl["no_aplica_en_la_primera_visita"] += 1
            continue
        landmarks = der[:1] if a.landmark == "primera" else [d for d in der if d["aplica"]]
        for d in landmarks:
            cod, s = primer_evento(der, p["desenlaces"], d["dia"], a.etiqueta)
            if s <= 0:
                continue
            cif = mw.predecir(d["x"], modelo)["cif"]
            L.append({"cod": cod, "s": s, "cif": cif, "x": d["x"], "pid": pid})   # x y pid: solo en memoria
    if len(L) < N_MIN:
        raise SystemExit(f"Menos de {N_MIN} landmarks evaluables: no se informa ninguna métrica.")
    res = {"modelo": modelo.get("modelo"), "metodo_ajuste": modelo.get("metodo_ajuste"),
           "landmark": a.landmark, "etiqueta": a.etiqueta, "n_pacientes_csv": len(pacientes),
           "metodo_aalen_johansen": METODO_AJ,
           "excluidos": {k: (v if v >= N_MIN or v == 0 else "<20") for k, v in excl.items()},
           "n_landmarks": len(L), "supresion": f"cifras con < {N_MIN} personas, casos o controles suprimidas",
           "metricas": metricas(L)}
    perfil = None
    if not a.sin_recalibrar:
        res["recalibracion"] = bloque_recalibracion(L, modelo)
        perfil = perfil_desde(L, res["recalibracion"], modelo, a)
    out = Path(a.salida); out.mkdir(parents=True, exist_ok=True)
    (out / "metricas_agregadas.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    nombres = {"solo_gastrostomia": "solo gastrostomía", "solo_vni": "solo VNI", "ambos": "ambos",
               "muerte": "muerte", "respiracion_antes_o_a_la_vez": "respiración antes o a la vez"}
    lin = ["# Validación externa: métricas agregadas", "",
           f"Landmarks evaluados: {len(L)} ({a.landmark}); etiqueta: {a.etiqueta}. Solo agregados; "
           f"cifras con < {N_MIN} suprimidas.", "",
           "| H | Desenlace | AUC [IC 95 %] | Casos / controles | Predicho / observado |", "|---|---|---|---|---|"]
    for f in res["metricas"]:
        auc_txt = "suprimido" if f["AUC"] is None else f"{f['AUC']:.3f} [{f['AUC_IC95'][0]:.3f}–{f['AUC_IC95'][1]:.3f}]"
        lin.append(f"| {f['H']} m | {nombres[f['causa']]} | {auc_txt} | {f['casos']} / {f['controles']} | "
                   f"{100 * f['predicho_medio']:.1f} / {100 * f['observado_aalen_johansen']:.1f} % |")
    if "recalibracion" in res:
        rc = res["recalibracion"]
        lin += ["", "## Recalibración del intercepto (δ sumado a β0 de cada causa)", "",
                "δ: " + ", ".join(f"{nombres[k]} {v:+.3f}" for k, v in rc["delta_intercepto"].items())
                + f" (causas recalibradas: {', '.join(nombres[c] for c in rc['causas_recalibradas']) or 'ninguna'}).",
                "", "| H | Desenlace | Pred. − obs. antes | Después (en muestra) | Después (validación cruzada) | Error por grupos antes / después (VC) |",
                "|---|---|---|---|---|---|"]
        for a0, a1, a2 in zip(rc["antes"], rc["despues_en_muestra"], rc["despues_validacion_cruzada_2_mitades"]):
            e0, e2 = a0["error_calibracion_grupos_pp"], a2["error_calibracion_grupos_pp"]
            lin.append(f"| {a0['H']} m | {nombres[a0['causa']]} | {a0['predicho_menos_observado_pp']:+.1f} pp | "
                       f"{a1['predicho_menos_observado_pp']:+.1f} pp | {a2['predicho_menos_observado_pp']:+.1f} pp | "
                       f"{'—' if e0 is None else f'{e0:.1f}'} / {'—' if e2 is None else f'{e2:.1f}'} pp |")
    (out / "metricas_agregadas.md").write_text("\n".join(lin) + "\n", encoding="utf-8")
    if not a.sin_recalibrar and perfil is not None:
        (out / "perfil_centro.json").write_text(json.dumps(perfil, indent=2, ensure_ascii=False), encoding="utf-8")
        ok, motivos = pc.validar_perfil(perfil, perfil["modelo_sha256_bytes"])
        print(f"perfil_centro.json: {'ACEPTADO' if ok else 'RECHAZADO'}"
              + ("" if ok else ": " + " ".join(pc.texto(m_) for m_ in motivos)))
    print("\n".join(lin))
    print(f"\nGuardado en {out}/ (metricas_agregadas.json y .md). Solo agregados.")


if __name__ == "__main__":
    main()

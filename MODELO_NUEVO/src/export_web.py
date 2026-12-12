#!/usr/bin/env python3
"""
export_web.py — Fase 0 del portal web: exporta TODO lo que la web necesita para reproducir el
modelo final exactamente, en modelo_FINAL/web/model/ (la web no edita nada de esa carpeta).

  modelo_web.json   modelo (variables, coeficientes, reglas, avisos, evento siguiente) + sha256
  golden/           pacientes SINTÉTICOS con todos los intermedios (motor_web.py), verificados
                    frente a src/03 (reajuste del modelo) y src/01 (pendientes y ventanas)
  resultados/       JSON AGREGADOS para el panel científico (sin filas por paciente; n >= 20)
  demo/             pacientes inventados con guion de demostración
  textos/           ALSFRS-R simplificado (es, ca), avisos y limitaciones
  README.md

Comprobaciones automáticas: sin identificadores ni filas de pacientes reales, S(H) + Σ CIF = 1,
sha256 coherente, golden = src/03 (< 1e-9) y derivación = src/01.
Ejecutar después de 03 y 10:  .venv/bin/python modelo_FINAL/src/export_web.py
"""
import ast
import copy
import datetime as dt
import hashlib
import importlib.util
import json
import math
import re
import shutil
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent            # modelo_FINAL/
SRC, RES, PROC = RAIZ / "src", RAIZ / "results", RAIZ / "data/processed"
WEB = RAIZ / "web/model"
VERSION = "1.0.0"
TOL = 1e-9
N_MIN = 20
sys.path.insert(0, str(SRC))
import motor_web as mw  # noqa: E402

warnings.simplefilter("ignore")


def cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, SRC / archivo)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def escribir_json(ruta, obj):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")


def limpio(o):
    """Convierte numpy/NaN a tipos JSON (NaN -> None)."""
    if isinstance(o, dict):
        return {str(k): limpio(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [limpio(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if math.isnan(float(o)) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


# --------------------------------------------------------------------------- #
# Textos (es y ca; el catalán está PENDIENTE DE REVISIÓN)
# --------------------------------------------------------------------------- #
AVISOS = {
    "no_aplica": {"es": "El modelo no aplica: en esta visita o en una anterior ya consta gastrostomía o ventilación no invasiva (VNI). El modelo es para personas que todavía no han recibido ninguna de las dos.",
                  "ca": "El model no s'aplica: en aquesta visita o en una d'anterior ja consta gastrostomia o ventilació no invasiva (VNI). El model és per a persones que encara no n'han rebut cap de les dues."},
    "sin_dfs": {"es": "Falta la fecha de inicio de los síntomas o el total del ALSFRS-R (no se puede calcular el ΔFS): la predicción respiratoria es menos fiable (AUC de VNI 0,56 en este grupo, frente a ~0,70).",
                "ca": "Falta la data d'inici dels símptomes o el total de l'ALSFRS-R (no es pot calcular el ΔFS): la predicció respiratòria és menys fiable (AUC de VNI 0,56 en aquest grup, enfront de ~0,70)."},
    "fuera_rango": {"es": "Valor poco habitual en los datos de entrenamiento (fuera de los percentiles 1-99): la predicción es menos fiable.",
                    "ca": "Valor poc habitual a les dades d'entrenament (fora dels percentils 1-99): la predicció és menys fiable."},
    "dato_antiguo": {"es": "La última medida es demasiado antigua (capacidad vital > 90 días, peso > 60 días) y se trata como ausente.",
                     "ca": "L'última mesura és massa antiga (capacitat vital > 90 dies, pes > 60 dies) i es tracta com a absent."},
    "pendiente_no_calculable": {"es": "No se puede calcular la pendiente (hacen falta al menos 2 medidas separadas >= 30 días en los últimos 6 meses); se imputa.",
                                "ca": "No es pot calcular el pendent (calen almenys 2 mesures separades >= 30 dies en els últims 6 mesos); s'imputa."},
    "autoinforme": {"es": "Las respuestas autoinformadas pueden diferir de las del equipo clínico: el modelo se entrenó con el ALSFRS-R administrado por evaluadores en ensayos clínicos.",
                    "ca": "Les respostes autoinformades poden diferir de les de l'equip clínic: el model es va entrenar amb l'ALSFRS-R administrat per avaluadors en assajos clínics."},
    "inicio_no_plausible": {"es": "La fecha de inicio de los síntomas no es plausible (posterior a la primera visita o más de 10 años antes); se trata como ausente.",
                            "ca": "La data d'inici dels símptomes no és plausible (posterior a la primera visita o més de 10 anys abans); es tracta com a absent."},
    "peso_salto_descartado": {"es": "Se ha descartado una medida de peso con un salto de más del 30 % respecto a la anterior (probable error).",
                              "ca": "S'ha descartat una mesura de pes amb un salt de més del 30 % respecte a l'anterior (probable error)."},
}
# Umbrales de cada aviso: rutas a campos numéricos de modelo_web.json (o cifras informativas)
UMBRALES_AVISO = {
    "no_aplica": {"campos": ["parametros.aplicabilidad.gastrostomia_q3_max",
                             "parametros.aplicabilidad.gastrostomia_si_q5b_informado",
                             "parametros.aplicabilidad.vni_r3_max", "parametros.aplicabilidad.absorbente"]},
    "sin_dfs": {"campos": ["parametros.dfs.puntuacion_max", "parametros.dfs.meses_min_exclusivo"],
                "informativo": {"auc_vni_subgrupo": 0.56, "auc_vni_resto_aprox": 0.70}},
    "fuera_rango": {"campos": ["variables[].p1", "variables[].p99"]},
    "dato_antiguo": {"campos": ["parametros.capacidad_vital.ventana_dias", "parametros.peso.ventana_dias"]},
    "pendiente_no_calculable": {"campos": ["parametros.pendientes.minimo_medidas",
                                           "parametros.pendientes.minimo_dias_entre_extremos",
                                           "parametros.pendientes.ventana_dias"]},
    "autoinforme": {"campos": []},
    "inicio_no_plausible": {"campos": ["parametros.inicio_sintomas.dia_inicio_min",
                                       "parametros.inicio_sintomas.dia_inicio_max"]},
    "peso_salto_descartado": {"campos": ["parametros.peso.salto_max_relativo"]},
}
LIMITACIONES = {
    "es": ["Entrenado con pacientes de ensayos clínicos (PRO-ACT); solo validación interna.",
           "Gastrostomía y VNI son tratamientos recibidos, no la necesidad clínica; se fechan en la visita en que se detectan (retraso mediano ~20 días).",
           "La muerte solo cuenta si ocurre <= 30 días tras la última visita: su probabilidad está infraestimada.",
           "La VNI se distingue de forma moderada (AUC ~0,71); un modelo de árboles con más variables lo hace algo mejor.",
           "Horizonte máximo de 12 meses; las covariables se congelan en la visita: hay que actualizar la predicción en cada visita.",
           "El evento siguiente es descriptivo poblacional, no una predicción individual.",
           "Apoyo a la decisión compartida: no sustituye el criterio clínico."],
    "ca": ["Entrenat amb pacients d'assajos clínics (PRO-ACT); només validació interna.",
           "La gastrostomia i la VNI són tractaments rebuts, no la necessitat clínica; es daten a la visita en què es detecten (retard mitjà ~20 dies).",
           "La mort només compta si passa <= 30 dies després de l'última visita: la seva probabilitat està infraestimada.",
           "La VNI es distingeix de manera moderada (AUC ~0,71); un model d'arbres amb més variables ho fa una mica millor.",
           "Horitzó màxim de 12 mesos; les covariables es congelen a la visita: cal actualitzar la predicció a cada visita.",
           "L'esdeveniment següent és descriptiu poblacional, no una predicció individual.",
           "Suport a la decisió compartida: no substitueix el criteri clínic."]}
ALSFRS = [  # (código, título es, título ca, opciones es 4..0, opciones ca 4..0)
    ("q1", "Habla", "Parla", ["Normal", "Alteraciones que se notan", "Se me entiende si repito", "Necesito apoyarme en otras formas de comunicarme", "He perdido el habla útil"],
     ["Normal", "Alteracions que es noten", "M'entenen si repeteixo", "Necessito recolzar-me en altres formes de comunicar-me", "He perdut la parla útil"]),
    ("q2", "Saliva", "Saliva", ["Normal", "Algo más de saliva; puedo babear por la noche", "Bastante saliva; babeo un poco", "Mucha saliva; babeo a veces", "Babeo mucho; necesito un pañuelo siempre"],
     ["Normal", "Una mica més de saliva; puc bavejar a la nit", "Bastant saliva; bavejo una mica", "Molta saliva; bavejo de vegades", "Bavejo molt; necessito un mocador sempre"]),
    ("q3", "Tragar", "Empassar", ["Normal", "A veces me atraganto", "He cambiado la textura de la comida", "Necesito alimentación por sonda como complemento", "No como nada por boca (solo por sonda)"],
     ["Normal", "De vegades m'ennuego", "He canviat la textura del menjar", "Necessito alimentació per sonda com a complement", "No menjo res per boca (només per sonda)"]),
    ("q4", "Escribir a mano", "Escriure a mà", ["Normal", "Lento o descuidado, pero se lee todo", "No se leen todas las palabras", "Puedo coger el bolígrafo pero no escribir", "No puedo coger el bolígrafo"],
     ["Normal", "Lent o descurat, però es llegeix tot", "No es llegeixen totes les paraules", "Puc agafar el bolígraf però no escriure", "No puc agafar el bolígraf"]),
    ("q5a", "Cortar la comida y usar cubiertos (sin gastrostomía)", "Tallar el menjar i fer servir coberts (sense gastrostomia)", ["Normal", "Algo lento y torpe, sin ayuda", "Corto casi todo, lento y con algo de ayuda", "Me la tienen que cortar; como solo, despacio", "Me tienen que dar de comer"],
     ["Normal", "Una mica lent i maldestre, sense ajuda", "Tallo gairebé tot, lent i amb una mica d'ajuda", "Me l'han de tallar; menjo sol, a poc a poc", "M'han de donar de menjar"]),
    ("q6", "Vestirse y asearse", "Vestir-se i rentar-se", ["Normal", "Solo, con esfuerzo o más despacio", "Ayuda a veces o con adaptaciones", "Necesito ayuda", "Dependo por completo"],
     ["Normal", "Sol, amb esforç o més a poc a poc", "Ajuda de vegades o amb adaptacions", "Necessito ajuda", "Depenc completament"]),
    ("q7", "Darse la vuelta en la cama", "Girar-se al llit", ["Normal", "Algo lento y torpe, sin ayuda", "Solo, con mucha dificultad", "Empiezo pero no termino solo", "No puedo"],
     ["Normal", "Una mica lent i maldestre, sense ajuda", "Sol, amb molta dificultat", "Començo però no acabo sol", "No puc"]),
    ("q8", "Caminar", "Caminar", ["Normal", "Algo de dificultad", "Camino con ayuda", "Muevo las piernas pero no camino", "No muevo las piernas"],
     ["Normal", "Una mica de dificultat", "Camino amb ajuda", "Moc les cames però no camino", "No moc les cames"]),
    ("q9", "Subir escaleras", "Pujar escales", ["Normal", "Lento", "Algo inestable o me canso", "Necesito ayuda", "No puedo"],
     ["Normal", "Lent", "Una mica inestable o em canso", "Necessito ajuda", "No puc"]),
    ("q10", "Falta de aire (R1)", "Falta d'aire (R1)", ["No", "Al caminar", "Al comer, bañarme o vestirme", "En reposo, sentado o tumbado", "Mucha; se plantea ayuda para respirar"],
     ["No", "En caminar", "En menjar, banyar-me o vestir-me", "En repòs, assegut o estirat", "Molta; es planteja ajuda per respirar"]),
    ("q11", "Respirar tumbado (R2)", "Respirar estirat (R2)", ["Sin problema", "Me cuesta algo dormir; uso hasta 2 almohadas", "Necesito más de 2 almohadas", "Solo puedo dormir sentado", "No puedo dormir"],
     ["Sense problema", "Em costa una mica dormir; faig servir fins a 2 coixins", "Necessito més de 2 coixins", "Només puc dormir assegut", "No puc dormir"]),
    ("q12", "Ayuda para respirar, ventilación (R3)", "Ajuda per respirar, ventilació (R3)", ["No uso", "Uso a ratos (BiPAP)", "Uso continuo por la noche", "Uso continuo día y noche", "Ventilación invasiva (traqueostomía)"],
     ["No en faig servir", "La faig servir a estones (BiPAP)", "Ús continu a la nit", "Ús continu dia i nit", "Ventilació invasiva (traqueostomia)"]),
]


# --------------------------------------------------------------------------- #
# Pacientes sintéticos (generados por código; nunca leídos de PRO-ACT)
# --------------------------------------------------------------------------- #
def items_de(bulbar, resp, motor_total, rng=None):
    """Ítems coherentes con unas subescalas (reparto determinista) y un total motor (Q4-Q9)."""
    def repartir(t, n):
        base = [t // n] * n
        for i in range(t % n):
            base[i] += 1
        return base
    b = int(bulbar)
    q3 = min(4, b)                       # Q3 lo más alto posible (evita "no aplica" involuntario)
    q1, q2 = repartir(b - q3, 2)
    r1, r2, r3 = repartir(int(resp) - 4, 2) + [4] if resp >= 4 else (0, 0, int(resp))
    mot = repartir(int(motor_total), 6)
    it = {"q1": q1, "q2": q2, "q3": q3, "q4": mot[0], "q5a": mot[1], "q6": mot[2], "q7": mot[3],
          "q8": mot[4], "q9": mot[5], "q10": r1, "q11": r2, "q12": r3}
    return it


def sinteticos():
    rng = np.random.default_rng(20261212)
    P = []

    def pac(id_, desc, registros, edad=60, sexo="hombre", inicio="no_bulbar", m0=18.0, **kw):
        P.append({"id": id_, "descripcion": desc, "edad": edad, "sexo": sexo, "inicio": inicio,
                  "meses_inicio_primera": m0, "registros": registros, **kw})

    def visita(dia, b, r, mot, vc=None, tipo="FVC", peso=None, unidad="kg", **kw):
        reg = {"dia": dia, "items": items_de(b, r, mot)}
        if vc is not None:
            reg.update(vc=vc, vc_tipo=tipo)
        if peso is not None:
            reg.update(peso=peso, peso_unidad=unidad)
        reg.update(kw)
        return reg

    # 1-24: típicos aleatorios con 1-6 visitas
    for i in range(24):
        n = int(rng.integers(1, 7))
        b, r, mot = int(rng.integers(7, 13)), int(rng.integers(9, 13)), int(rng.integers(12, 25))
        vc, w = float(rng.integers(55, 110)), float(rng.integers(50, 95))
        regs, d = [], 0.0
        for k in range(n):
            regs.append(visita(d, b, r, mot, vc=vc, tipo="FVC" if i % 3 else "SVC", peso=w))
            d += float(rng.integers(25, 100))
            b = max(4, b - int(rng.integers(0, 2))); r = max(8, r - int(rng.integers(0, 2)))
            mot = max(4, mot - int(rng.integers(0, 3))); vc = max(30.0, vc - float(rng.integers(0, 8)))
            w = round(w * (1 - float(rng.uniform(0, 0.04))), 1)
        pac(f"S{i + 1:02d}", "típico aleatorio", regs, edad=int(rng.integers(35, 78)),
            sexo="mujer" if i % 2 else "hombre", inicio=["no_bulbar", "bulbar"][i % 4 == 0],
            m0=float(rng.integers(6, 48)))
    # Ausentes de cada variable
    pac("A01", "sin capacidad vital", [visita(0, 11, 12, 20, peso=70), visita(60, 10, 12, 19, peso=69)])
    pac("A02", "sin peso", [visita(0, 11, 12, 20, vc=80), visita(60, 10, 11, 19, vc=76)])
    pac("A03", "sin edad", [visita(0, 10, 12, 18, vc=85, peso=66)], edad=None)
    pac("A04", "sin sexo", [visita(0, 10, 12, 18, vc=85, peso=66)], sexo=None)
    pac("A05", "inicio desconocido", [visita(0, 10, 11, 18, vc=75, peso=72)], inicio="desconocido")
    pac("A06", "sin fecha de inicio (sin ΔFS)", [visita(0, 10, 11, 18, vc=75, peso=72)], m0=None)
    pac("A07", "solo subescalas sin total (sin ΔFS)",
        [{"dia": 0, "bulbar": 10, "respiratoria": 11, "vc": 80, "vc_tipo": "FVC", "peso": 70, "peso_unidad": "kg"}])
    pac("A08", "subescalas con total",
        [{"dia": 0, "bulbar": 10, "respiratoria": 11, "total": 35, "vc": 80, "vc_tipo": "FVC", "peso": 70, "peso_unidad": "kg"},
         {"dia": 45, "bulbar": 9, "respiratoria": 11, "total": 33, "vc": 77, "vc_tipo": "FVC", "peso": 69, "peso_unidad": "kg"}])
    pac("A09", "todo ausente salvo ALSFRS", [visita(0, 9, 10, 15)], edad=None, sexo=None,
        inicio="desconocido", m0=None)
    # Fuera de rango
    pac("R01", "edad muy alta", [visita(0, 10, 11, 18, vc=70, peso=65)], edad=88)
    pac("R02", "edad muy baja", [visita(0, 12, 12, 23, vc=100, peso=80)], edad=22)
    pac("R03", "capacidad vital muy baja", [visita(0, 9, 10, 14, vc=22, peso=60)])
    pac("R04", "capacidad vital muy alta", [visita(0, 12, 12, 24, vc=145, peso=85)])
    pac("R05", "bulbar muy baja", [visita(0, 2, 11, 18, vc=70, peso=60)])
    pac("R06", "pérdida de peso grande (-25 %, saltos < 30 %)",
        [visita(0, 10, 11, 18, vc=70, peso=80), visita(40, 9, 11, 17, vc=68, peso=66),
         visita(80, 8, 10, 16, vc=65, peso=60)])
    pac("R07", "inicio muy reciente (ΔFS alto)", [visita(0, 9, 11, 14, vc=70, peso=70)], m0=2.0)
    # Ventanas en el límite: capacidad vital (89/90/91 días)
    for k, gap in enumerate((89, 90, 91)):
        pac(f"W0{k + 1}", f"capacidad vital medida {gap} días antes",
            [{"dia": 0, "vc": 82, "vc_tipo": "FVC"}, visita(gap, 10, 11, 18, peso=70)])
    # Peso (59/60/61 días)
    for k, gap in enumerate((59, 60, 61)):
        pac(f"W0{k + 4}", f"peso medido {gap} días antes",
            [{"dia": 0, "peso": 72, "peso_unidad": "kg"}, {"dia": 1, "peso": 70, "peso_unidad": "kg"},
             visita(1 + gap, 10, 11, 18, vc=80)])
    # Pendiente: separación 29/30/31 días
    for k, gap in enumerate((29, 30, 31)):
        pac(f"W0{k + 7}", f"pendiente con dos visitas separadas {gap} días",
            [visita(0, 11, 12, 20, vc=85, peso=70), visita(gap, 10, 12, 19, vc=80, peso=70)])
    # Pendiente: la ventana de 6 meses (182,64 días) incluye/excluye
    pac("W10", "pendiente: visita antigua justo fuera de 182,64 días",
        [visita(0, 12, 12, 22, vc=95, peso=70), visita(183, 10, 11, 20, vc=85, peso=69),
         visita(213, 9, 11, 19, vc=82, peso=69)])
    pac("W11", "pendiente: visita antigua justo dentro de 182,64 días",
        [visita(0, 12, 12, 22, vc=95, peso=70), visita(182, 10, 11, 20, vc=85, peso=69),
         visita(212, 9, 11, 19, vc=82, peso=69)])
    # Saltos de peso > 30 % y unidades
    pac("P01", "salto de peso +36 % descartado",
        [visita(0, 11, 12, 20, vc=80, peso=70), visita(30, 11, 12, 20, vc=80, peso=95),
         visita(60, 10, 12, 19, vc=78, peso=68)])
    pac("P02", "salto de peso -35 % descartado",
        [visita(0, 11, 12, 20, vc=80, peso=80), visita(30, 11, 12, 20, vc=80, peso=52),
         visita(60, 10, 12, 19, vc=78, peso=77)])
    pac("P03", "peso en libras", [visita(0, 11, 12, 20, vc=80, peso=165, unidad="lb"),
                                  visita(40, 10, 12, 19, vc=78, peso=160, unidad="lb")])
    pac("P04", "peso sin unidad, resto en libras (se deduce lb)",
        [visita(0, 11, 12, 20, vc=80, peso=170, unidad="lb"), visita(40, 10, 12, 19, vc=78, peso=166, unidad=None)])
    pac("P05", "peso sin ninguna unidad (se supone kg)",
        [visita(0, 11, 12, 20, vc=80, peso=70, unidad=None), visita(40, 10, 12, 19, vc=78, peso=68, unidad=None)])
    # FVC frente a SVC
    pac("V01", "FVC y SVC en la ventana: se usa FVC",
        [{"dia": 0, "vc": 70, "vc_tipo": "SVC"}, {"dia": 5, "vc": 75, "vc_tipo": "FVC"}, visita(10, 10, 11, 18, peso=70)])
    pac("V02", "solo SVC", [visita(0, 10, 11, 18, vc=72, tipo="SVC", peso=70),
                            visita(50, 10, 11, 17, vc=68, tipo="SVC", peso=69)])
    pac("V03", "FVC antigua (> 90 días) y SVC reciente: se usa SVC",
        [{"dia": 0, "vc": 85, "vc_tipo": "FVC"}, {"dia": 80, "vc": 70, "vc_tipo": "SVC"}, visita(100, 10, 11, 18, peso=70)])
    pac("V04", "intentos de capacidad vital fuera de 10-200 % descartados",
        [{"dia": 0, "vc_intentos": [5, 250, 78], "vc_tipo": "FVC"}, visita(0, 10, 11, 18, peso=70)])
    pac("V05", "todos los intentos fuera de rango (capacidad vital ausente)",
        [{"dia": 0, "vc_intentos": [5, 230], "vc_tipo": "FVC"}, visita(0, 10, 11, 18, peso=70)])
    # Inicio no plausible
    pac("O01", "inicio > 10 años antes (no plausible)", [visita(0, 10, 11, 18, vc=75, peso=70)], m0=125.0)
    pac("O02", "inicio posterior a la primera visita (no plausible)", [visita(0, 10, 11, 18, vc=75, peso=70)], m0=-2.0)
    pac("O03", "inicio ~10 años antes, justo dentro del límite (plausible)", [visita(0, 10, 11, 18, vc=75, peso=70)], m0=119.9)
    # Visitas el mismo día
    pac("D01", "dos registros el mismo día (se promedian)",
        [visita(0, 11, 12, 20, vc=80, peso=70), visita(0, 9, 11, 18, vc=84, peso=72),
         visita(45, 10, 11, 19, vc=78, peso=70)])
    d02 = visita(0, 10, 12, 20, vc=80, peso=70)
    d02b = copy.deepcopy(d02); d02b["items"]["q3"] = 1; d02b["items"]["q2"] = 4
    pac("D02", "mismo día: un registro con Q3 = 1 (evento antes de promediar -> no aplica)",
        [d02, d02b, visita(40, 10, 12, 19, vc=78, peso=70)])
    # No aplica
    v = visita(0, 10, 12, 20, vc=80, peso=70); v["items"]["q12"] = 3
    pac("N01", "R3 = 3 (VNI) -> no aplica", [v])
    v = visita(0, 10, 12, 20, vc=80, peso=70); v["items"]["q5b"] = 2
    pac("N02", "Q5b informado (gastrostomía) -> no aplica", [v])
    v = visita(0, 3, 11, 18, vc=70, peso=60); v["items"]["q3"] = 1
    pac("N03", "Q3 = 1 -> no aplica", [v])
    v1 = visita(30, 9, 11, 18, vc=75, peso=68); v1["items"]["q12"] = 3
    pac("N04", "evento en la 2.ª visita; la 3.ª, aunque normal, no aplica (absorbente)",
        [visita(0, 10, 12, 20, vc=80, peso=70), v1, visita(60, 9, 12, 18, vc=74, peso=67)])
    pac("N05", "casilla 'ya tiene gastrostomía' -> no aplica",
        [visita(0, 10, 12, 20, vc=80, peso=70, gastrostomia=True)])
    # Autoinforme
    pac("U01", "visita autoinformada", [visita(0, 11, 12, 20, vc=80, peso=70),
                                        visita(30, 10, 11, 19, autoinforme=True)])
    return P


# --------------------------------------------------------------------------- #
def exportar_modelo(modelo, lm):
    cont = lm.CONTINUAS
    reglas = {
        "dias_por_mes": mw.DIAS_MES, "horizonte_max_meses": mw.HMAX,
        "intervalo_mes_s": "(t0 + 30,44·(s−1), t0 + 30,44·s]",
        "dia_cero": "primera visita del paciente (día 0); todos los tiempos en días desde ella",
        "mismo_dia": "ítems y totales promediados; marcas de evento calculadas ANTES de promediar (cualquier registro del día)",
        "alsfrs_r_total": "media de los totales dados; si falta y están los 12 ítems, su suma (Q5 = Q5a o, si falta, Q5b); fuera de 0-48 -> ausente",
        "bulbar": "Q1 + Q2 + Q3 (ítems promediados del día); ver parametros.alsfrs.items_bulbar",
        "respiratoria": "R1 + R2 + R3 (Q10 + Q11 + Q12)",
        "capacidad_vital": {"rango_intento_pct": [mw.VC_MIN, mw.VC_MAX], "agregado": "máximo de intentos válidos; por día y tipo, máximo",
                            "ventana_dias": mw.VENTANA_VC, "regla": "última FVC con día en [t0-90, t0]; si no hay, última SVC en esa ventana; si no, ausente (vc_tipo ausente)"},
        "peso": {"unidades": {"kg": 1.0, "lb": mw.LB_A_KG}, "sin_unidad": "unidad más frecuente entre las medidas con unidad del paciente (empate: kg); si ninguna, kg",
                 "agregado": "media por día (en kg)", "salto_max_relativo": mw.SALTO_PESO,
                 "filtro": "se descarta la medida si |peso/último_aceptado − 1| > 0,30 (la primera siempre se acepta)",
                 "referencia": "primera medida aceptada", "ventana_dias": mw.VENTANA_PESO,
                 "peso_pct_cambio": "(último aceptado en [t0-60, t0] / primero aceptado − 1) · 100; NEGATIVO = pérdida"},
        "inicio_sintomas": {"dia_inicio": "−meses_inicio_primera · 30,44", "plausible_dias": [mw.ONSET_MIN, mw.ONSET_MAX],
                            "meses_desde_inicio": "(t0 − día_inicio) / 30,44; ausente si no plausible"},
        "dfs": "(48 − alsfrs_r_total) / meses_desde_inicio, solo si meses_desde_inicio > 0; si no, ausente",
        "pendientes": {"ventana_dias": mw.VENTANA_PENDIENTE, "incluye_extremos": True,
                       "minimo_medidas": 2, "minimo_dias_entre_primera_y_ultima": mw.SPAN_MIN_PENDIENTE,
                       "metodo": "MCO de valor frente a tiempo en meses (días/30,44); unidades por mes",
                       "pend_bulbar": "serie de visitas ALSFRS (bulbar)", "pend_vc": "serie diaria de capacidad vital: FVC si hay ese día, si no SVC"},
        "aplicabilidad": "no aplica si esta visita o cualquier anterior tiene Q3 <= 1, Q5b informado o R3 <= 3 (absorbente)",
        "imputacion": "continuas ausentes -> mediana del entrenamiento; indicador <var>_ausente = 1 solo si el indicador existe en el modelo",
        "softmax": "p_0 = 1/(1+Σexp η_k), p_k = exp η_k /(1+Σexp η_k); estable restando max(0, η)",
        "cif": "S(0)=1; S(s)=S(s−1)·p_0(s); CIF_k(H) = Σ_{s<=H} S(s−1)·p_k(s)",
    }
    med = modelo["medianas_imputacion"]
    rangos = modelo["rangos_entrenamiento"]
    indicadores = modelo["indicadores_ausente"]
    variables = []
    for v in modelo["variables"]:
        e = {"nombre": v}
        if v == "const":
            e.update(tipo="intercepto", valor=1.0)
        elif v.endswith("_ausente"):
            e.update(tipo="indicador", de=v[:-8], valor="1 si la variable está ausente, si no 0")
        elif v in cont:
            u, txt = cont[v]
            e.update(tipo="continua", escala="unidades clínicas originales (sin estandarizar ni centrar)",
                     mediana_imputacion=med[v], p1=rangos[v]["p1"], p99=rangos[v]["p99"],
                     odds_ratio_presentado=txt, unidad_or=u,
                     unidad={"bulbar": "puntos (0-12)", "respiratoria": "puntos (0-12)", "vc": "% del previsto",
                             "peso_pct_cambio": "% (negativo = pérdida)", "dfs": "puntos/mes", "pend_bulbar": "puntos/mes",
                             "pend_vc": "%/mes", "edad": "años", "meses_desde_inicio": "meses"}.get(v, ""))
        elif v == "sexo_mujer":
            e.update(tipo="binaria", valor="1 mujer, 0 hombre", referencia="hombre",
                     ausente=f"se imputa la moda del entrenamiento ({modelo['moda_sexo_mujer']})")
        elif v == "vc_SVC":
            e.update(tipo="binaria", valor="1 si vc_tipo == 'SVC'", referencia="FVC (también 0 si la capacidad vital está ausente)")
        elif v == "inicio_bulbar":
            e.update(tipo="dummy", valor="1 si inicio == 'bulbar' ('limb and bulbar' cuenta como bulbar)", referencia="no_bulbar")
        elif v == "inicio_desconocido":
            e.update(tipo="dummy", valor="1 si inicio == 'desconocido'", referencia="no_bulbar")
        elif v in ("s", "s2"):
            e.update(tipo="horizonte", valor="s (mes 1..12)" if v == "s" else "s² (sin centrar ni escalar)")
        variables.append(e)
    js = {
        "version": VERSION, "fecha": dt.date.today().isoformat(),
        "modelo": "super-landmark en tiempo discreto; regresión logística multinomial (riesgos competitivos)",
        "metodo_ajuste": modelo.get("metodo_ajuste"), "bloques_modelo_final": modelo.get("bloques_modelo_final", []),
        "categorias": ["sin_evento", "solo_gastrostomia", "solo_vni", "ambos", "muerte"],
        "categoria_referencia": "sin_evento",
        "variables": variables,
        "coeficientes": {c: {v: modelo["coeficientes"][c][v] for v in modelo["variables"]}
                         for c in ["solo_gastrostomia", "solo_vni", "ambos", "muerte"]},
        "horizonte": {"forma": modelo["forma_horizonte"], "terminos": {"s": "s", "s2": "s²"},
                      "centrado": False, "escalado": False, "valores_s": list(range(1, mw.HMAX + 1))},
        "indicadores_ausente": indicadores,
        "alias_indicadores": modelo["alias_indicadores"],
        "nota_alias": "meses_desde_inicio_ausente no existe en el modelo: está fusionado con dfs_ausente (coinciden > 99,5 %); dfs_ausente se calcula solo con la ausencia de dfs",
        "referencia_contribuciones": {"continuas": "mediana de entrenamiento", "sexo_mujer": modelo["moda_sexo_mujer"],
                                      "vc_tipo": "FVC", "inicio": "no_bulbar", "indicadores": 0},
        "parametros": copy.deepcopy(mw.PARAMETROS),
        "reglas": reglas,
        "nota_parametros": "Los números que usa el motor están SOLO en 'parametros' (campos explícitos). 'reglas' es documentación en texto.",
        "avisos": [{"codigo": k, "texto": t, "umbral": UMBRALES_AVISO.get(k),
                    "estado_traduccion_ca": "pendiente de revisión"} for k, t in AVISOS.items()],
        "evento_siguiente": modelo.get("evento_siguiente"),
        "salidas": {"cif_horizontes_mostrados": [3, 6, 12],
                    "p_respiracion_antes_o_a_la_vez": "CIF_solo_vni + CIF_ambos",
                    "p_nutricion_primero": "CIF_solo_gastrostomia", "p_sin_evento": "S(H)"},
    }
    return js


def con_sha(js):
    sin = {k: v for k, v in js.items() if k != "sha256"}
    canon = json.dumps(sin, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    js["sha256"] = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    js["sha256_nota"] = "sha256 de json.dumps(objeto sin 'sha256' ni 'sha256_nota', sort_keys=True, separators=(',', ':'), ensure_ascii=False) en UTF-8"
    return js


# Funciones de app/motor.py que usa motor_web.py, con sus números permitidos y el motivo
MOTOR_APP_PERMITIDOS = {
    "vector_diseno": set(), "_beta": set(), "fuera_de_rango": set(), "referencia": set(),
    "_falta": set(),
    "_horizonte": {3, 6, 7},        # solo la rama 'tramos'; el modelo final usa 'cuadratico' (s, s²)
    "contribuciones": {6},          # s por defecto; el horizonte se excluye de la contribución -> no influye
}


def _numeros_en(nodo):
    return [(n.lineno, n.value) for n in ast.walk(nodo)
            if isinstance(n, ast.Constant) and isinstance(n.value, (int, float))
            and not isinstance(n.value, bool)]


def comprobar_constantes(ruta_json):
    """Falla si motor_web.py (o las funciones que usa de app/motor.py) usa algún número que no
    esté en modelo_web.json -> parametros (o en el propio modelo: coeficientes, medianas, rangos)."""
    js = json.loads(ruta_json.read_text(encoding="utf-8"))
    assert js["parametros"] == json.loads(json.dumps(mw.PARAMETROS)), "parametros del JSON != motor_web.PARAMETROS"
    arbol = ast.parse((SRC / "motor_web.py").read_text(encoding="utf-8"))
    errores = []
    for nodo in arbol.body:
        if isinstance(nodo, (ast.FunctionDef, ast.ClassDef)):
            errores += [(nodo.name, l, v) for l, v in _numeros_en(nodo) if v not in (0, 1)]
        elif isinstance(nodo, (ast.Assign, ast.AnnAssign)):
            nombres = [t.id for t in getattr(nodo, "targets", [getattr(nodo, "target", None)]) if isinstance(t, ast.Name)]
            if "PARAMETROS" not in nombres:          # el resto debe derivar de PARAMETROS
                errores += [("modulo:" + ",".join(nombres), l, v) for l, v in _numeros_en(nodo)]
    arbol_app = ast.parse((RAIZ / "app/motor.py").read_text(encoding="utf-8"))
    usadas = set(re.findall(r"motor\.(\w+)", (SRC / "motor_web.py").read_text(encoding="utf-8")))
    for nodo in arbol_app.body:
        if isinstance(nodo, ast.FunctionDef) and (nodo.name in usadas or nodo.name in MOTOR_APP_PERMITIDOS):
            permitidos = MOTOR_APP_PERMITIDOS.get(nodo.name)
            assert permitidos is not None, f"motor_web usa app/motor.{nodo.name}, sin revisar"
            errores += [("app/motor." + nodo.name, l, v) for l, v in _numeros_en(nodo)
                        if v not in (0, 1) and v not in permitidos]
    assert not errores, f"constantes fuera de parametros: {errores}"
    # Cada constante de módulo de motor_web coincide con un valor de 'parametros'
    planos = set()

    def aplanar(o):
        if isinstance(o, dict):
            for v in o.values():
                aplanar(v)
        elif isinstance(o, list):
            for v in o:
                aplanar(v)
        elif isinstance(o, (int, float)) and not isinstance(o, bool):
            planos.add(float(o))
    aplanar(js["parametros"])
    for nombre in dir(mw):
        val = getattr(mw, nombre)
        if nombre.isupper() and isinstance(val, (int, float)) and not isinstance(val, bool):
            assert float(val) in planos, f"motor_web.{nombre} = {val} no está en parametros"
    print("  constantes: todas las de motor_web.py están en modelo_web.json -> parametros")


def escribir_sha_bytes(ruta):
    """modelo_web.json.sha256 = sha256 de los BYTES del archivo tal cual (formato sha256sum:
    '<hex>  modelo_web.json' + salto de línea). Es lo que verifica la web."""
    h = hashlib.sha256(ruta.read_bytes()).hexdigest()
    destino = ruta.with_name(ruta.name + ".sha256")
    destino.write_text(f"{h}  {ruta.name}\n", encoding="ascii")
    leido = destino.read_text(encoding="ascii").split()[0]
    assert leido == hashlib.sha256(ruta.read_bytes()).hexdigest(), "sha256 de bytes no coincide"
    print(f"  sha256 de los bytes de {ruta.name}: {h} (en {destino.name})")
    return h


def comprobar_sha(ruta):
    js = json.loads(ruta.read_text(encoding="utf-8"))
    sin = {k: v for k, v in js.items() if k not in ("sha256", "sha256_nota")}
    canon = json.dumps(sin, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    assert hashlib.sha256(canon.encode("utf-8")).hexdigest() == js["sha256"], "sha256 no coincide"


# --------------------------------------------------------------------------- #
def exportar_golden(modelo, lm, m01):
    P = sinteticos()
    golden, filas_x = [], []
    for p in P:
        der = mw.derivar(p)
        visitas = []
        for k, d in enumerate(der):
            x = d["x"]
            reg = {"indice_visita": k, "dia": d["dia"], "aplica": d["aplica"],
                   "visita_agregada": {kk: d["visita"][kk] for kk in
                                       ("n_registros", "evt_gastro", "evt_vni", "items", "bulbar",
                                        "respiratoria", "total", "total_calculado", "autoinforme")},
                   "variables_derivadas": x, "avisos": d["avisos"]}
            if d["aplica"]:
                pr = mw.predecir(x, modelo)
                reg["avisos"] = d["avisos"] + mw.fuera_de_rango(x, modelo)
                reg["nombres_diseno"] = modelo["variables"]
                reg.update(pr)
                S = np.array(pr["S"]); C = np.array(pr["cif"])
                assert np.abs(S + C.sum(axis=1) - 1).max() < 1e-12, (p["id"], k)
                assert (np.diff(C, axis=0) >= -1e-15).all(), "CIF decreciente"
                filas_x.append((p["id"], k, x, C, S))
            visitas.append(reg)
        if len(der) > 1 and all(d["aplica"] for d in der[:2]):
            delta = mw.delta_eta(der[0]["x"], der[1]["x"], modelo)
        else:
            delta = None
        golden.append({"id": p["id"], "descripcion": p["descripcion"], "sintetico": True,
                       "entrada": {k: p[k] for k in ("edad", "sexo", "inicio", "meses_inicio_primera", "registros")},
                       "visitas": visitas, "delta_eta_visita0_a_1": delta})
    verificar_golden(filas_x, lm, modelo)
    verificar_derivacion(P, m01)
    destino = WEB / "golden"
    if destino.exists():
        shutil.rmtree(destino)
    for g in golden:
        escribir_json(destino / f"{g['id']}.json", limpio(g))
    escribir_json(destino / "index.json", limpio({
        "n_pacientes": len(golden), "n_visitas": sum(len(g["visitas"]) for g in golden),
        "n_visitas_que_aplican": len(filas_x), "tolerancia": TOL,
        "pacientes": [{"id": g["id"], "descripcion": g["descripcion"], "n_visitas": len(g["visitas"])} for g in golden],
        "nota": "Pacientes SINTÉTICOS generados por código (export_web.py), nunca copiados de PRO-ACT."}))
    return len(golden), len(filas_x)


def verificar_golden(filas_x, lm, modelo):
    """El golden (motor_web/motor.py) coincide con src/03 reajustando el modelo final."""
    filas = pd.read_parquet(PROC / "landmarks.parquet")
    L = filas.drop_duplicates("landmark_id").drop(columns=["s", "y"]).reset_index(drop=True)
    par = lm.aprender(L, modelo["forma_horizonte"])
    res, cols = lm.ajustar(filas, par)
    assert cols == modelo["variables"]
    for j, c in enumerate(["solo_gastrostomia", "solo_vni", "ambos", "muerte"]):
        for i, v in enumerate(cols):
            assert abs(res.params.iloc[i, j] - modelo["coeficientes"][c][v]) < 1e-10
    df = pd.DataFrame([{k: (np.nan if v is None else v) for k, v in x.items()} for _, _, x, _, _ in filas_x])
    ref = lm.predecir_cif(res, par, df)
    dif = max(np.abs(ref[i, :, 1:] - C).max() for i, (_, _, _, C, _) in enumerate(filas_x))
    difS = max(np.abs(ref[i, :, 0] - S).max() for i, (_, _, _, _, S) in enumerate(filas_x))
    assert dif < TOL and difS < TOL, (dif, difS)
    print(f"  golden = src/03 en {len(filas_x)} visitas (máx. dif CIF {dif:.1e}, S {difS:.1e})")


def verificar_derivacion(P, m01):
    """Pendientes y ventanas de motor_web = funciones de src/01."""
    n = 0
    for sid, p in enumerate(P):
        der = mw.derivar(p)
        if not der:
            continue
        vis = pd.DataFrame({"subject_id": sid, "dia": [d["dia"] for d in der],
                            "bulbar": [np.nan if d["visita"]["bulbar"] is None else d["visita"]["bulbar"] for d in der]})
        ref = m01.pendiente_ventana(vis, "dia", "bulbar", vis)
        for d, r in zip(der, ref):
            a = d["x"]["pend_bulbar"]
            assert (a is None and np.isnan(r)) or abs(a - r) < 1e-12, (p["id"], a, r)
            n += 1
        serie, _ = mw._serie_vc(p["registros"])
        for tipo in ("FVC", "SVC"):
            pts = pd.DataFrame([{"subject_id": sid, "dia_vc": d_, "vc": v_} for (d_, t), v_ in serie.items() if t == tipo])
            if len(pts):
                j = m01.unir_ultimo(vis[["subject_id", "dia"]], pts, "dia_vc", m01.VENTANA_VC, ["vc"])
                for d, r in zip(der, j.vc):
                    u = mw._ultimo(sorted((dd, vv) for (dd, t), vv in serie.items() if t == tipo), d["dia"], mw.VENTANA_VC)
                    assert (u is None and np.isnan(r)) or abs(u[1] - r) < 1e-12, (p["id"], tipo)
    print(f"  derivación = src/01 (pendientes y ventanas) en {n} visitas")


# --------------------------------------------------------------------------- #
def degradacion_voz():
    """Tabla de degradación generada por 09_voz_degradacion.py (results/voz_degradacion.json)."""
    ruta = RES / "voz_degradacion.json"
    if not ruta.exists():
        raise SystemExit("Falta results/voz_degradacion.json: ejecuta src/09_voz_degradacion.py")
    d = json.loads(ruta.read_text(encoding="utf-8"))
    real = {(f["H"], f["causa"]): f["AUC"] for f in d["filas"] if f["escenario"] == "real"}
    mejor = f"voz_{d['mejor_conjunto']}_tramo"
    d["resumen_auc"] = [{"H": f["H"], "causa": f["causa"], "bulbar_real": real[(f["H"], f["causa"])],
                         "voz_mejor_conjunto": f["AUC"], "voz_intervalo": f["AUC_intervalo"]}
                        for f in d["filas"] if f["escenario"] == mejor]
    return d


def exportar_resultados(lm, modelo):
    out = WEB / "resultados"
    if out.exists():
        shutil.rmtree(out)
    rng = np.random.default_rng(42)
    # Flujo (TRIPOD)
    ev = pd.read_parquet(PROC / "eventos.parquet")
    r = ev[ev.tiene_alsfrs_r == 1]
    flujo = {"pacientes_alsfrs": len(ev), "sin_alsfrs_r": int((ev.tiene_alsfrs_r == 0).sum()),
             "con_alsfrs_r": len(r), "excluidos_una_visita": int(r.excl_una_visita.sum()),
             "excluidos_evento_primera_visita": int(r.excl_evento_primera_visita.sum()),
             "muestra_principal": int(r.muestra_principal.sum()),
             "primer_evento": r[r.muestra_principal].primer_evento.value_counts().to_dict(),
             "landmarks": int(pd.read_parquet(PROC / "landmarks.parquet").landmark_id.nunique())}
    escribir_json(out / "flujo.json", limpio(flujo))
    # Rendimiento (AUC con IC, calibración por deciles) desde las OOF del modelo final
    filas = pd.read_parquet(PROC / "landmarks.parquet")
    L = filas.drop_duplicates("landmark_id").sort_values("landmark_id").reset_index(drop=True)
    pred = pd.read_parquet(PROC / "predicciones_cv.parquet").set_index("landmark_id").loc[L.landmark_id]
    cif = np.zeros((len(L), 12, 5))
    for h in (3, 6, 12):
        for j, c in enumerate(["solo_gastrostomia", "solo_vni", "ambos", "muerte"], start=1):
            cif[:, h - 1, j] = pred[f"cif_{c}_{h}m"].to_numpy()
    rend = {}
    for cj, mk in {"primera_visita": (L.primera_visita == 1).to_numpy(), "todas_las_visitas": np.ones(len(L), bool)}.items():
        Ls = L[mk].reset_index(drop=True)
        met, calib = lm.evaluar(Ls, cif[mk])
        ic = lm.bootstrap_auc(Ls, {"m": cif[mk]}, 300, rng)
        rend[cj] = [{"H": int(x.H), "causa": x.causa, "AUC": x.AUC, "AUC_IC95": list(ic[("m", x.H, x.causa)]),
                     "casos": x.casos, "controles": x.controles, "predicho_medio": x.pred,
                     "observado_aalen_johansen": x.obs, "error_calibracion_deciles": x.ici,
                     "deciles": [{"predicho": a, "observado": b, "n": int(n)} for a, b, n in calib[(x.H, x.causa)]]}
                    for x in met.itertuples()]
        for f in rend[cj]:
            assert all(d["n"] >= N_MIN for d in f["deciles"])
    escribir_json(out / "rendimiento.json", limpio({"nota": "CV 5 folds por paciente; predicciones fuera de fold; IC por bootstrap de pacientes (300)", **rend}))
    # Subgrupos y Lizio (05)
    m05 = cargar("robustez", "05_robustez.py")
    L_main, _ = m05.cargar_principal()
    sg = m05.parte_c(L_main, np.random.default_rng(42))
    sg = sg[sg.n >= N_MIN]
    escribir_json(out / "subgrupos.json", limpio({"H": 12, "landmark": "primera visita", "n_minimo": N_MIN,
        "filas": [{"variable": x.variable, "subgrupo": x.subgrupo, "causa": x.causa, "n": x.n, "casos": x.casos,
                   "AUC": x.AUC, "AUC_IC95": list(x.ic), "predicho": x.pred, "observado": x.obs,
                   "diferencia_pp": x.dif_pp} for x in sg.itertuples()]}))
    tb, calib_b, excl = m05.parte_b(L_main, np.random.default_rng(42))
    escribir_json(out / "lizio.json", limpio({
        "referencia": "Lizio A, et al. BMJ Neurol Open. 2026;8:e001336. doi:10.1136/bmjno-2025-001336 (AF-PM)",
        "formula": "logit(p) = 3,324 + 0,073·edad − 0,694·bulbar − 0,032·FVC%", "H": 6, "excluidos": excl,
        "filas": [{"grupo": x.grupo, "modelo": x.modelo, "n": x.n, "casos": x.casos, "controles": x.controles,
                   "AUC": x.AUC, "AUC_IC95": list(x.ic), "brier": x.brier, "predicho": x.pred, "observado": x.obs,
                   "error_calibracion_deciles": x.ici, "diferencia_auc_nuestro_menos_lizio": list(x.dif)} for x in tb.itertuples()],
        "deciles": {f"{g}|{m}": [{"predicho": a, "observado": b} for a, b in v] for (g, m), v in calib_b.items()}}))
    # Ablación
    ab = pd.read_csv(RES / "ablacion.csv")
    escribir_json(out / "ablacion.json", limpio({"bloques_aceptados": modelo.get("bloques_modelo_final", []),
        "advertencia": "comparar varios bloques con la misma CV es algo optimista", "filas": ab.to_dict("records")}))
    # Ventana de muerte (desde el md generado por 04)
    txt = (RES / "sensibilidad_ventana_muerte.md").read_text(encoding="utf-8")
    vm = []
    for lin in txt.splitlines():
        m = re.match(r"\| (\d+) m \| ([^|]+) \| (.+) \|$", lin)
        if m:
            celdas = [c.strip() for c in m.group(3).split("|")]
            for w, c in zip((30, 60, 90), celdas):
                a, pr, ob = re.match(r"([\d.]+) · ([\d.]+) / ([\d.]+) %", c).groups()
                vm.append({"H": int(m.group(1)), "causa": m.group(2).strip(), "ventana_dias": w,
                           "AUC": float(a), "predicho_pct": float(pr), "observado_pct": float(ob)})
    escribir_json(out / "ventana_muerte.json", {"principal_dias": 30, "filas": vm})
    # Utilidad clínica (06)
    m06 = cargar("utilidad", "06_utilidad_clinica.py")
    Lu = m06.cargar()
    ut = []
    for d in m06.DECISIONES:
        cur, cif_all, regla = m06.curvas(Lu, d)
        t100 = m06.por_100(Lu, d)
        ut.append({"id": d["id"], "titulo": d["titulo"], "H": d["H"], "regla": d["regla_txt"],
                   "incidencia_total": cif_all, "curva": cur.to_dict("records"),
                   "por_cada_100": t100.to_dict("records")})
    escribir_json(out / "utilidad.json", limpio({"min_eventos_grupo": m06.MIN_EVENTOS, "margen_nb": m06.MARGEN_NB, "decisiones": ut}))
    # Voz (resumen agregado) y evento siguiente
    voz = json.load(open(RES / "voz_metricas_modelo.json", encoding="utf-8"))
    escribir_json(out / "voz.json", limpio({"usado_en_el_calculo": False,
        "cita": "Dubbioso R, et al. Scientific Data. 2024;11:800 (VOC-ALS)",
        "n_pacientes": voz["n_pacientes"], "n_bulbar_le6": voz["n_bulbar_le6"],
        "mejor_conjunto": voz["mejor_conjunto"],
        "metricas": {k: {kk: v[kk] for kk in ("MAE", "MAE_IC", "spearman", "spearman_IC", "bulbar_le6")}
                     for k, v in voz["metricas"].items()},
        "degradacion": degradacion_voz(),
        "conclusion": "La voz no sustituye a la subescala bulbar del ALSFRS-R; no se usa en el cálculo."}))
    escribir_json(out / "evento_siguiente.json", limpio(modelo.get("evento_siguiente")))
    # Validación interna-externa (12_validacion_interna_externa.py): JSON agregado, grupos n >= 20
    vie = RES / "validacion_interna_externa.json"
    if not vie.exists():
        escribir_json(out / "validacion_interna_externa.json", {"pendiente": True})
    else:
        v = json.loads(vie.read_text(encoding="utf-8"))
        for part in ("principal", "secundario"):
            v[part]["resultados"] = [f for f in v[part]["resultados"] if f["n"] >= N_MIN]
            v[part]["grupos"] = {g: n for g, n in v[part]["grupos"].items() if n >= N_MIN}
        v["grupos_crudos"] = {g: n for g, n in v.get("grupos_crudos", {}).items() if n >= N_MIN}
        v["nota"] = ("Dejar un grupo fuera (los grupos aproximan orígenes; PRO-ACT no identifica el "
                     "ensayo). Detalle y conclusión: modelo_FINAL/results/validacion_interna_externa.md")
        escribir_json(out / "validacion_interna_externa.json", limpio(v))


# --------------------------------------------------------------------------- #
DEMO = [
    ("demo_bulbar_rapido", "Marta, 67 años, inicio bulbar con progresión rápida", 67, "mujer", "bulbar", 9,
     [(0, 9, 12, 17, 86, 63), (60, 8, 12, 15, 83, 61), (120, 7, 11, 13, 79, 58.5)],
     "Riesgo alto de gastrostomía primero; mostrar la curva, la vista de familia y '¿y después?'."),
    ("demo_espinal_vc", "Jordi, 58 años, inicio espinal, capacidad vital en descenso y bulbar conservada", 58, "hombre", "no_bulbar", 16,
     [(0, 12, 11, 14, 76, 82), (90, 12, 10, 11, 65, 81), (180, 11, 9, 9, 54, 79)],
     "Semáforo rojo de 'respiración antes o a la vez': caso para hablar pronto de la gastrostomía. Mostrar la evolución entre visitas y el cambio de η."),
    ("demo_lento", "Lucía, 49 años, progresión lenta", 49, "mujer", "no_bulbar", 40,
     [(0, 12, 12, 18, 98, 64), (120, 12, 12, 17, 96, 64)],
     "Semáforo verde; mensaje tranquilizador en la vista de familia."),
    ("demo_mayor_svc", "Antonio, 72 años, capacidad vital baja medida con SVC", 72, "hombre", "no_bulbar", 22,
     [(0, 11, 11, 11, 66, 75), (60, 10, 10, 10, 60, 73)],
     "Riesgo respiratorio alto y de muerte; mostrar la tabla 3/6/12 y las contribuciones."),
    ("demo_sin_inicio", "Carmen, 61 años, sin fecha de inicio de síntomas", 61, "mujer", "desconocido", None,
     [(0, 11, 11, 14, None, 58)],
     "Aviso 'sin ΔFS' (predicción respiratoria menos fiable) y capacidad vital ausente."),
    ("demo_no_aplica", "Pere, 64 años, ya usa VNI intermitente", 64, "hombre", "no_bulbar", 30,
     [(0, 10, 9, 12, 55, 70)],
     "El modelo no aplica (R3 = 3): mostrar el mensaje y el evento siguiente descriptivo desde la VNI."),
]


def exportar_demo(modelo):
    pacientes = []
    for id_, desc, edad, sexo, inicio, m0, vis, guion in DEMO:
        regs = []
        for dia, b, r, mot, vc, w in vis:
            reg = {"dia": dia, "items": items_de(b, r, mot)}
            if vc is not None:
                reg.update(vc=vc, vc_tipo="SVC" if "svc" in id_ else "FVC")
            reg.update(peso=w, peso_unidad="kg")
            regs.append(reg)
        if id_ == "demo_no_aplica":
            regs[0]["items"]["q12"] = 3
        p = {"id": id_, "descripcion": desc, "inventado": True, "edad": edad, "sexo": sexo,
             "inicio": inicio, "meses_inicio_primera": m0, "registros": regs, "guion": guion}
        der = mw.derivar(p)
        ult = der[-1]
        if ult["aplica"]:
            pr = mw.predecir(ult["x"], modelo)
            p["resultado_esperado_ultima_visita"] = {
                "p_respiracion_antes_o_a_la_vez_12m": pr["p_respiracion_antes_o_a_la_vez"][11],
                "cif_12m": dict(zip(["solo_gastrostomia", "solo_vni", "ambos", "muerte"], pr["cif"][11]))}
        else:
            p["resultado_esperado_ultima_visita"] = "no_aplica"
        pacientes.append(p)
    escribir_json(WEB / "demo/pacientes_demo.json", limpio({
        "nota": "Pacientes INVENTADOS (nombres ficticios), verosímiles; no proceden de PRO-ACT.",
        "orden_sugerido": [p["id"] for p in pacientes], "pacientes": pacientes}))


def exportar_textos():
    t = WEB / "textos"
    for lang, idx_t, idx_o in (("es", 1, 3), ("ca", 2, 4)):
        escribir_json(t / f"alsfrs_r_{lang}.json", {
            "aviso": {"es": "Redacción simplificada de la escala ALSFRS-R; no es la versión validada.",
                      "ca": "Redacció simplificada de l'escala ALSFRS-R; no és la versió validada."}[lang],
            "estado": "pendiente de revisión" if lang == "ca" else "redacción simplificada (no validada)",
            "puntuacion": "la primera opción vale 4 y la última 0",
            "items": [{"codigo": it[0], "titulo": it[idx_t], "opciones": [{"valor": 4 - i, "texto": o} for i, o in enumerate(it[idx_o])]}
                      for it in ALSFRS]})
        escribir_json(t / f"avisos_{lang}.json", {"estado": "pendiente de revisión" if lang == "ca" else "definitivo",
                                                  "avisos": {k: v[lang] for k, v in AVISOS.items()}})
        escribir_json(t / f"limitaciones_{lang}.json", {"estado": "pendiente de revisión" if lang == "ca" else "definitivo",
                                                        "limitaciones": LIMITACIONES[lang]})


def comprobar_privacidad():
    """Ningún identificador ni fila de paciente real en web/model/."""
    patron = re.compile(r"subject_id|landmark_id|\bPZ0\d\d|\bCT0\d\d")
    for f in WEB.rglob("*.json"):
        txt = f.read_text(encoding="utf-8")
        assert not patron.search(txt), f"posible identificador en {f}"
    # Ningún conteo por debajo de N_MIN en subgrupos ni deciles
    sg = json.loads((WEB / "resultados/subgrupos.json").read_text(encoding="utf-8"))
    assert all(r["n"] >= N_MIN for r in sg["filas"])
    vie = json.loads((WEB / "resultados/validacion_interna_externa.json").read_text(encoding="utf-8"))
    if not vie.get("pendiente"):
        for part in ("principal", "secundario"):
            assert all(f["n"] >= N_MIN for f in vie[part]["resultados"])
            assert all(n >= N_MIN for n in vie[part]["grupos"].values())
    print("  privacidad: sin identificadores; subgrupos y deciles con n >= 20; golden y demo sintéticos")


README = """# web/model — Exportación del modelo final para el portal web

**La web no edita nada de esta carpeta.** Todo lo genera `modelo_FINAL/src/export_web.py` a partir
del modelo final (`results/modelo_coeficientes.json`) y de los resultados agregados. Si falta algo,
se pide; no se calcula en la web.

Regenerar (desde la raíz del repo, después de `03_modelo_landmark.py` y `10_evento_siguiente.py`):
```bash
.venv/bin/python modelo_FINAL/src/export_web.py
```
El script comprueba automáticamente: golden = `src/03` (< 1e-9), derivación = `src/01`,
S(H) + Σ CIF = 1, sha256 de `modelo_web.json`, y ausencia de identificadores o filas de pacientes.

| Archivo | Contenido |
|---|---|
| `modelo_web.json` | Versión, fecha, sha256 de contenido, método de ajuste; variables en orden (tipo, escala, referencia, mediana, p1/p99); coeficientes por categoría (intercepto `const`, horizonte `s`, `s2`); indicadores y alias; reglas de derivación (ventanas, filtros, mínimos); avisos (códigos, textos es/ca, umbrales); evento siguiente (descriptivo). |
| `modelo_web.json.sha256` | sha256 de los **bytes** de `modelo_web.json` (formato `sha256sum`). Es el que debe verificar la web. |
| `golden/*.json` | Pacientes **sintéticos** (generados por código) con todas las visitas y, en cada visita que aplica: variables derivadas, vector de diseño con nombres, η por categoría y mes, p por categoría y mes, S(s), CIF H = 1..12, P(respiración antes o a la vez), avisos y contribuciones; Δη entre las dos primeras visitas. `golden/index.json` los lista. Tolerancia 1e-9. |
| `resultados/*.json` | Agregados para el panel científico: flujo, rendimiento (AUC con IC y calibración por deciles a 6/12 m), subgrupos (n >= 20), Lizio (AUC, Brier, deciles), ablación, ventana de muerte, utilidad (beneficio neto por umbral y "por cada 100"), voz (resumen), evento siguiente y validación interna-externa (`pendiente`). Nunca un valor por paciente. |
| `demo/pacientes_demo.json` | Pacientes inventados con historia verosímil, resultado esperado y guion de demostración. |
| `textos/` | ALSFRS-R simplificado (es, ca) con su aviso; avisos y limitaciones (es, ca). **El catalán está pendiente de revisión.** |
| `golden_recalibracion/` | Pacientes sintéticos (los de `golden/`) × perfiles de δ (MODEL_SPEC §17), con todos los intermedios. Los genera `src/export_recalibracion.py`. |
| `perfiles_centro/` | Esquema del perfil de centro, perfil de ejemplo (**sintético, no es un centro real**) y ejemplos de rechazo con sus mensajes. |

> **No volver a ejecutar `export_web.py` sin necesidad:** escribe la fecha del día en `modelo_web.json`, así que en otro día
> cambia su sha256 (y el de bytes) aunque el modelo sea el mismo, e invalida los perfiles de centro ya emitidos. Para
> regenerar solo la recalibración, usar `src/export_recalibracion.py` (no toca `modelo_web.json` ni `golden/`).

Formato de entrada de un paciente (golden y demo): `edad`, `sexo` (`mujer`/`hombre`/null), `inicio`
(`bulbar`/`no_bulbar`/`desconocido`), `meses_inicio_primera` (o null) y `registros`: lista con `dia`
(días desde la primera visita) y opcionalmente `items` (`q1`..`q12`, `q5a`, `q5b`), o `bulbar`,
`respiratoria`, `total`; `gastrostomia`/`vni` (bool); `vc` o `vc_intentos` + `vc_tipo`; `peso` +
`peso_unidad`; `autoinforme`. Reglas exactas: `../docs/MODEL_SPEC.md` y `modelo_web.json` → `reglas`.
"""


def main():
    lm = cargar("modelo_landmark", "03_modelo_landmark.py")
    m01 = cargar("preparar", "01_preparar_datos.py")
    modelo = json.load(open(RES / "modelo_coeficientes.json", encoding="utf-8"))
    WEB.mkdir(parents=True, exist_ok=True)
    js = con_sha(exportar_modelo(modelo, lm))
    escribir_json(WEB / "modelo_web.json", limpio(js))
    comprobar_sha(WEB / "modelo_web.json")
    comprobar_constantes(WEB / "modelo_web.json")
    escribir_sha_bytes(WEB / "modelo_web.json")
    print(f"modelo_web.json (sha256 {js['sha256'][:12]}…)")
    n, nv = exportar_golden(modelo, lm, m01)
    print(f"golden: {n} pacientes sintéticos, {nv} visitas que aplican")
    exportar_resultados(lm, modelo)
    print("resultados/ exportados")
    exportar_demo(modelo)
    exportar_textos()
    (WEB / "README.md").write_text(README, encoding="utf-8")
    comprobar_privacidad()
    print("OK: todas las comprobaciones superadas")


if __name__ == "__main__":
    main()

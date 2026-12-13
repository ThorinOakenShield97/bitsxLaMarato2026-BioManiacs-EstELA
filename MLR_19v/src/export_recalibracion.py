#!/usr/bin/env python3
"""
export_recalibracion.py — Exporta lo necesario para la recalibración por centro en la web
(MODEL_SPEC §17) SIN tocar modelo_web.json ni los golden existentes:

  web/model/golden_recalibracion/   pacientes SINTÉTICOS × perfiles de δ, con todos los intermedios
  web/model/perfiles_centro/        esquema del perfil, perfil de ejemplo (sintético) y ejemplos
                                    de rechazo con sus mensajes

Comprobaciones: (1) con offsets = None y con δ = 0, motor_web reproduce BIT A BIT todos los
golden actuales; (2) con δ != 0 coincide con un cálculo independiente (intercepto desplazado,
validar.cif_desde) < 1e-12; (3) S(H) + Σ CIF = 1; (4) el sha256 de bytes de modelo_web.json y
el contenido de golden/ no cambian; (5) los perfiles válidos se aceptan y los de rechazo se
rechazan con el motivo esperado.

    .venv/bin/python modelo_FINAL/src/export_recalibracion.py
"""
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
SRC, RES, WEB = RAIZ / "src", RAIZ / "results", RAIZ / "web/model"
sys.path.insert(0, str(SRC))
import motor_web as mw      # noqa: E402
import perfil_centro as pc  # noqa: E402

warnings.simplefilter("ignore")
TOL = 1e-12
PACIENTES = ["S01", "S02", "S03", "S04", "S05", "S06", "A06", "R01", "R05", "V02", "D01", "N04"]


def cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def huella(carpeta):
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(carpeta.glob("*.json"))}


def sha_bytes():
    return hashlib.sha256((WEB / "modelo_web.json").read_bytes()).hexdigest()


def escribir(ruta, obj):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")


def comprobar_golden_actuales(modelo):
    """offsets=None y δ = 0 reproducen bit a bit los golden actuales."""
    cero = {c: 0.0 for c in pc.CATEGORIAS}
    n = 0
    for f in sorted((WEB / "golden").glob("*.json")):
        if f.name == "index.json":
            continue
        g = json.loads(f.read_text(encoding="utf-8"))
        der = mw.derivar(g["entrada"])
        for v, d in zip(g["visitas"], der):
            if not v["aplica"]:
                continue
            for off in (None, cero):
                pr = mw.predecir(d["x"], modelo, offsets=off)
                for k in ("cif", "S", "eta_por_mes", "p_por_mes", "diseno_por_mes",
                          "p_respiracion_antes_o_a_la_vez"):
                    assert json.loads(json.dumps(pr[k])) == v[k], (f.name, k, off is None)
            n += 1
    print(f"  golden actuales reproducidos bit a bit con offsets=None y δ = 0 ({n} visitas)")


def perfiles_prueba():
    vie = json.loads((RES / "validacion_interna_externa.json").read_text(encoding="utf-8"))
    rec = vie["principal"]["recalibracion"]
    return [
        {"id": "delta_cero", "nombre": "sin recalibrar (δ = 0)", "delta": {c: 0.0 for c in pc.CATEGORIAS},
         "origen": "control: debe dar lo mismo que golden/"},
        {"id": "delta_grupo_solo_SVC_mensual", "nombre": "δ del grupo solo_SVC·mensual",
         "delta": rec["solo_SVC·mensual"]["delta_intercepto"],
         "origen": "validación interna-externa (modelo entrenado sin ese grupo); solo valores de prueba"},
        {"id": "delta_grupo_otros", "nombre": "δ del grupo otros", "delta": rec["otros"]["delta_intercepto"],
         "origen": "validación interna-externa (modelo entrenado sin ese grupo); solo valores de prueba"},
    ]


def main():
    modelo = json.loads((RES / "modelo_coeficientes.json").read_text(encoding="utf-8"))
    validar = cargar("validar", RAIZ / "external_validation/validar.py")
    ew = cargar("export_web", SRC / "export_web.py")
    sha0, huella0 = sha_bytes(), huella(WEB / "golden")
    sha_fichero = (WEB / "modelo_web.json.sha256").read_text(encoding="ascii").split()[0]
    assert sha0 == sha_fichero, "modelo_web.json no coincide con su .sha256"

    comprobar_golden_actuales(modelo)

    # Golden de recalibración
    perfiles = perfiles_prueba()
    sint = {p["id"]: p for p in ew.sinteticos()}
    beta = mw.motor._beta(modelo)
    i_const = modelo["variables"].index("const")
    destino = WEB / "golden_recalibracion"
    if destino.exists():
        shutil.rmtree(destino)
    nvis = 0
    for pid in PACIENTES:
        p = sint[pid]
        der = mw.derivar(p)
        salida = {"id": pid, "descripcion": p["descripcion"], "sintetico": True,
                  "entrada": {k: p[k] for k in ("edad", "sexo", "inicio", "meses_inicio_primera", "registros")},
                  "perfiles": []}
        for pf in perfiles:
            delta = pf["delta"]
            visitas = []
            for k, d in enumerate(der):
                reg = {"indice_visita": k, "dia": d["dia"], "aplica": d["aplica"],
                       "variables_derivadas": d["x"], "avisos": d["avisos"]}
                if d["aplica"]:
                    pr = mw.predecir(d["x"], modelo, offsets=delta)
                    # Comprobación independiente: intercepto desplazado (validar.cif_desde)
                    b = beta.copy(); b[i_const] += np.array([delta[c] for c in pc.CATEGORIAS])
                    D = validar.disenos([d["x"]], modelo)
                    ref = validar.cif_desde(D, b)[0]
                    assert np.abs(ref - np.array(pr["cif"])).max() < TOL, (pid, pf["id"])
                    S, C = np.array(pr["S"]), np.array(pr["cif"])
                    assert np.abs(S + C.sum(axis=1) - 1).max() < TOL
                    reg["avisos"] = d["avisos"] + mw.fuera_de_rango(d["x"], modelo)
                    reg["nombres_diseno"] = modelo["variables"]
                    reg.update(pr)
                    nvis += 1
                visitas.append(reg)
            salida["perfiles"].append({"id": pf["id"], "nombre": pf["nombre"], "origen": pf["origen"],
                                       "delta": delta, "visitas": visitas})
        escribir(destino / f"{pid}.json", ew.limpio(salida))
    escribir(destino / "index.json", {
        "n_pacientes": len(PACIENTES), "perfiles": [{k: pf[k] for k in ("id", "nombre", "origen", "delta")} for pf in perfiles],
        "n_visitas_que_aplican_por_perfil": nvis // len(perfiles), "tolerancia": 1e-9,
        "formula": "η_k(s) = x(s)·β_k + δ_k (δ_k sumado a β0_k en todos los meses); resto idéntico a golden/",
        "modelo_sha256_bytes": sha0,
        "nota": "Pacientes SINTÉTICOS (los mismos de golden/); con δ = 0 los valores coinciden bit a bit con golden/."})
    print(f"  golden_recalibracion: {len(PACIENTES)} pacientes × {len(perfiles)} perfiles ({nvis} visitas con predicción)")

    # Perfil de ejemplo (conjunto SINTÉTICO de validar.py)
    pcdir = WEB / "perfiles_centro"
    if pcdir.exists():
        shutil.rmtree(pcdir)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, str(RAIZ / "external_validation/validar.py"),
                        str(RAIZ / "external_validation/datos_sinteticos/sintetico.csv"), "--salida", tmp,
                        "--nombre-centro", "Ejemplo sintético",
                        "--etiqueta-perfil", "ejemplo sintético, no es un centro real"],
                       check=True, capture_output=True)
        ejemplo = json.loads((Path(tmp) / "perfil_centro.json").read_text(encoding="utf-8"))
    ok, motivos = pc.validar_perfil(ejemplo, sha0)
    assert ok, motivos
    escribir(pcdir / "ejemplo_sintetico.json", ejemplo)
    escribir(pcdir / "esquema_perfil_centro.json", pc.ESQUEMA)
    # Ejemplos de rechazo, con el motivo esperado
    rechazos = []
    for caso, cambio, clave in [
            ("sha256 distinto", lambda q: q.update(modelo_sha256_bytes="0" * 64), "sha256"),
            ("δ fuera de rango", lambda q: q["delta"].update(solo_vni=2.0), "delta"),
            ("δ con < 20 eventos", lambda q: q["delta"].update(ambos=0.3), "eventos"),
            ("n < 20", lambda q: q.update(n_pacientes=12), "n")]:
        q = json.loads(json.dumps(ejemplo))
        q["nombre"] = f"RECHAZO: {caso}"
        cambio(q)
        ok, motivos = pc.validar_perfil(q, sha0)
        assert not ok and len(motivos) == 1 and motivos[0]["codigo"] == clave, (caso, motivos)
        m = motivos[0]
        rechazos.append({"caso": caso, "codigo_motivo": m["codigo"], "perfil": q,
                         "plantilla_es": pc.MENSAJES[m["codigo"]]["es"], "plantilla_ca": pc.MENSAJES[m["codigo"]]["ca"],
                         "valores": m["valores"],
                         "texto_referencia_es": pc.texto(m, "es"), "texto_referencia_ca": pc.texto(m, "ca")})
    escribir(pcdir / "ejemplos_rechazo.json", {"nota": ("Perfiles inválidos para tests de la web; cada uno debe rechazarse "
                                                        "con su código. El mensaje es una plantilla con marcadores; los "
                                                        "valores van aparte y la web les da formato con la configuración "
                                                        "regional (ver esquema: x-formato-marcadores, x-nombres-causa). "
                                                        "'texto_referencia_*' es solo una referencia (coma decimal)."),
                                               "casos": rechazos})
    print(f"  perfiles_centro: esquema, ejemplo sintético (aceptado) y {len(rechazos)} ejemplos de rechazo")

    # Nada previo ha cambiado
    assert sha_bytes() == sha0, "¡modelo_web.json ha cambiado!"
    assert huella(WEB / "golden") == huella0, "¡golden/ ha cambiado!"
    print(f"OK: modelo_web.json sin cambios (sha256 de bytes {sha0[:12]}…) y golden/ intacto")


if __name__ == "__main__":
    main()

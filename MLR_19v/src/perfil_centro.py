"""
perfil_centro.py — Formato, esquema y validación del "perfil de centro" (recalibración del
intercepto por centro, MODEL_SPEC §17).

Un perfil contiene un desplazamiento δ_k por causa (k = solo_gastrostomia, solo_vni, ambos,
muerte) que se suma al intercepto β0_k del modelo en todos los meses. Lo genera
external_validation/validar.py con los datos del centro (solo agregados) y lo aplica el motor
(motor_web.predecir(..., offsets=perfil["delta"])).

Reglas de validación (también en el esquema exportado, "x-reglas-validacion"):
  - el sha256 de bytes del modelo debe coincidir con web/model/modelo_web.json.sha256;
  - |δ_k| <= 1,5 en todas las causas;
  - cada causa con δ_k != 0 necesita >= 20 eventos a 12 meses;
  - n >= 20 pacientes.
"""
import datetime as dt

CATEGORIAS = ["solo_gastrostomia", "solo_vni", "ambos", "muerte"]
VERSION_FORMATO = "1.0"
REGLAS = {"delta_max_abs": 1.5, "eventos_min_por_causa_recalibrada": 20, "n_min": 20,
          "horizonte_ajuste_meses": 12}

# Mensajes como PLANTILLAS con marcadores; los valores van aparte y la web les da formato con la
# configuración regional (es/ca: coma decimal). Python solo los formatea para la consola y como
# texto de referencia en los ejemplos.
MENSAJES = {
    "sha256": {"es": "El perfil se calculó para otra versión del modelo (el sha256 no coincide con "
                     "modelo_web.json.sha256): no se puede aplicar.",
               "ca": "El perfil es va calcular per a una altra versió del model (el sha256 no coincideix "
                     "amb modelo_web.json.sha256): no es pot aplicar."},
    "delta": {"es": "El desplazamiento de «{causa}» (δ = {delta}) supera ±{delta_max}. Indica que la "
                    "población del centro es demasiado distinta de la de entrenamiento: recalibrar el "
                    "intercepto no basta y habría que reentrenar el modelo con datos de ese centro.",
              "ca": "El desplaçament de «{causa}» (δ = {delta}) supera ±{delta_max}. Indica que la "
                    "població del centre és massa diferent de la d'entrenament: recalibrar l'intercepte "
                    "no n'hi ha prou i caldria reentrenar el model amb dades d'aquest centre."},
    "eventos": {"es": "La causa «{causa}» tiene δ distinto de 0 pero menos de {eventos_min} eventos a "
                      "12 meses ({eventos}): la estimación es demasiado inestable.",
                "ca": "La causa «{causa}» té δ diferent de 0 però menys de {eventos_min} esdeveniments a "
                      "12 mesos ({eventos}): l'estimació és massa inestable."},
    "n": {"es": "El perfil se basa en {n} pacientes; hacen falta al menos {n_min}.",
          "ca": "El perfil es basa en {n} pacients; en calen almenys {n_min}."},
    "formato": {"es": "El perfil no tiene el formato esperado: {detalle}.",
                "ca": "El perfil no té el format esperat: {detalle}."},
}
NOMBRES_CAUSA = {
    "es": {"solo_gastrostomia": "solo gastrostomía", "solo_vni": "solo VNI", "ambos": "ambas a la vez",
           "muerte": "muerte"},
    "ca": {"solo_gastrostomia": "només gastrostomia", "solo_vni": "només VNI", "ambos": "totes dues alhora",
           "muerte": "mort"},
}
FORMATO_MARCADORES = {
    "delta": {"tipo": "numero", "decimales": 2, "signo": "siempre"},
    "delta_max": {"tipo": "numero", "decimales": 1},
    "eventos": {"tipo": "entero_o_texto", "nota": "entero, o el texto '<20' tal cual"},
    "eventos_min": {"tipo": "entero"}, "n": {"tipo": "entero"}, "n_min": {"tipo": "entero"},
    "causa": {"tipo": "categoria", "nombres": "NOMBRES_CAUSA[idioma][codigo]"},
    "detalle": {"tipo": "texto"},
}


def _formatear(nombre, valor, idioma):
    """Formato de referencia (es/ca: coma decimal). La web debe usar su configuración regional."""
    f = FORMATO_MARCADORES[nombre]
    if f["tipo"] == "categoria":
        return NOMBRES_CAUSA[idioma].get(valor, valor)
    if f["tipo"] == "numero":
        txt = f"{valor:{'+' if f.get('signo') == 'siempre' else ''}.{f['decimales']}f}"
        return txt.replace(".", ",")
    return str(valor)


def texto(motivo, idioma="es"):
    """Rellena la plantilla del motivo con sus valores formateados (referencia/consola)."""
    return MENSAJES[motivo["codigo"]][idioma].format(
        **{k: _formatear(k, v, idioma) for k, v in motivo["valores"].items()})


ESQUEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Perfil de centro (recalibración del intercepto)",
    "type": "object",
    "required": ["tipo", "version_formato", "nombre", "fecha", "modelo_sha256_bytes", "delta",
                 "n_pacientes", "eventos_12m", "metodo", "calibracion", "etiqueta"],
    "properties": {
        "tipo": {"const": "perfil_centro"},
        "version_formato": {"const": VERSION_FORMATO},
        "nombre": {"type": "string", "description": "Nombre del centro o del conjunto de datos"},
        "fecha": {"type": "string", "format": "date"},
        "etiqueta": {"type": "string", "description": "p. ej. 'ejemplo sintético, no es un centro real'"},
        "modelo_sha256_bytes": {"type": "string", "pattern": "^[0-9a-f]{64}$",
                                "description": "Debe coincidir con web/model/modelo_web.json.sha256"},
        "delta": {"type": "object", "required": CATEGORIAS, "additionalProperties": False,
                  "properties": {c: {"type": "number"} for c in CATEGORIAS},
                  "description": "δ_k sumado a β0_k (coeficiente 'const') en todos los meses s = 1..12"},
        "causas_recalibradas": {"type": "array", "items": {"enum": CATEGORIAS}},
        "n_pacientes": {"type": "integer", "minimum": 0},
        "eventos_12m": {"type": "object", "required": CATEGORIAS,
                        "properties": {c: {"oneOf": [{"type": "integer", "minimum": 20}, {"const": "<20"}]}
                                       for c in CATEGORIAS},
                        "description": "Eventos observados a 12 meses por causa (< 20 suprimido como '<20')"},
        "metodo": {"type": "string"},
        "calibracion": {"type": "object",
                        "description": "Agregados: antes, después en la muestra y después con validación cruzada (2 mitades)",
                        "properties": {k: {"type": "array"} for k in
                                       ("antes", "despues_en_muestra", "despues_validacion_cruzada_2_mitades")}},
    },
    "x-reglas-validacion": REGLAS,
    "x-mensajes-rechazo": MENSAJES,
    "x-formato-marcadores": FORMATO_MARCADORES,
    "x-nombres-causa": NOMBRES_CAUSA,
}


def crear_perfil(nombre, delta, causas_recalibradas, n, eventos, calibracion, sha_modelo, etiqueta,
                 fecha=None):
    return {"tipo": "perfil_centro", "version_formato": VERSION_FORMATO, "nombre": nombre,
            "fecha": fecha or dt.date.today().isoformat(), "etiqueta": etiqueta,
            "modelo_sha256_bytes": sha_modelo,
            "delta": {c: float(delta.get(c, 0.0)) for c in CATEGORIAS},
            "causas_recalibradas": list(causas_recalibradas), "n_pacientes": int(n),
            "eventos_12m": {c: (int(eventos[c]) if eventos[c] >= REGLAS["eventos_min_por_causa_recalibrada"]
                                else "<20") for c in CATEGORIAS},
            "metodo": ("Intercepto por causa: δ_k iguala la incidencia acumulada predicha media y la "
                       "observada (Aalen-Johansen) a 12 meses en los datos del centro; causas con < 20 "
                       "eventos, δ = 0. Se aplica sumando δ_k a η_k en todos los meses."),
            "calibracion": calibracion}


def validar_perfil(perfil, sha_modelo_bytes):
    """Devuelve (aceptado, motivos). Cada motivo es {"codigo", "valores"}: la plantilla está en
    MENSAJES[codigo][idioma] y los valores van sin formatear (la web les da formato)."""
    R = REGLAS
    motivos = []
    falta = [k for k in ESQUEMA["required"] if k not in perfil]
    if falta or perfil.get("tipo") != "perfil_centro":
        return False, [{"codigo": "formato", "valores": {"detalle": f"faltan {falta}" if falta else "tipo incorrecto"}}]
    if perfil["modelo_sha256_bytes"] != sha_modelo_bytes:
        motivos.append({"codigo": "sha256", "valores": {}})
    for c in CATEGORIAS:
        d = perfil["delta"].get(c)
        if not isinstance(d, (int, float)):
            motivos.append({"codigo": "formato", "valores": {"detalle": f"delta['{c}'] no es un número"}})
            continue
        if abs(d) > R["delta_max_abs"]:
            motivos.append({"codigo": "delta", "valores": {"causa": c, "delta": float(d),
                                                           "delta_max": R["delta_max_abs"]}})
        ev = perfil["eventos_12m"].get(c)
        if d != 0 and (ev == "<20" or (isinstance(ev, (int, float)) and ev < R["eventos_min_por_causa_recalibrada"])):
            motivos.append({"codigo": "eventos", "valores": {"causa": c, "eventos": ev,
                                                             "eventos_min": R["eventos_min_por_causa_recalibrada"]}})
    if perfil.get("n_pacientes", 0) < R["n_min"]:
        motivos.append({"codigo": "n", "valores": {"n": perfil.get("n_pacientes", 0), "n_min": R["n_min"]}})
    return not motivos, motivos

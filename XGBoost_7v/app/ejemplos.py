"""Personas FICTICIAS para la demostración. Ningún valor procede de pacientes reales."""


def _items(q1, q2, q3, q4, q5, q6, q7, q8, q9, q10, q11, q12, q5b=False):
    return {"q1": q1, "q2": q2, "q3": q3, "q4": q4, "q5": q5, "q6": q6, "q7": q7, "q8": q8,
            "q9": q9, "q10": q10, "q11": q11, "q12": q12, "q5b": q5b}


def _sub(mes, bulbar, respiratoria, motora, fvc=None, svc=None, peso=None):
    return {"mes": mes, "fuente": "subescalas", "bulbar": bulbar, "respiratoria": respiratoria,
            "motora": motora, "fvc": fvc, "svc": svc, "peso": peso,
            "gastrostomia": False, "ventilacion": False}


def _it(mes, items, fvc=None, svc=None, peso=None):
    return {"mes": mes, "fuente": "items", "items": items, "fvc": fvc, "svc": svc, "peso": peso,
            "gastrostomia": False, "ventilacion": False}


EJEMPLOS = {
    "REF": {
        "alias": "Caso de referencia",
        "descripcion": "Reproduce example.json en la segunda visita",
        "edad": 62, "meses_inicio_primera": 15,
        "visitas": [
            _sub(0, 10, 7, 16, fvc=78, peso=70.0),
            _sub(3, 9, 6, 15, fvc=70, peso=65.8),
        ],
    },
    "A": {
        "alias": "Persona A",
        "descripcion": "Afectación bulbar y pérdida de peso, introducida con los 12 ítems",
        "edad": 67, "meses_inicio_primera": 9,
        "visitas": [
            _it(0, _items(3, 3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4), fvc=88, peso=63.0),
            _it(2, _items(2, 3, 3, 4, 4, 4, 4, 4, 3, 4, 4, 4), fvc=84, peso=61.0),
            _it(4, _items(2, 2, 2, 4, 3, 4, 4, 3, 3, 4, 3, 4), fvc=79, peso=58.5),
        ],
    },
    "B": {
        "alias": "Persona B",
        "descripcion": "Capacidad vital en descenso; la última medida es SVC",
        "edad": 58, "meses_inicio_primera": 16,
        "visitas": [
            _sub(0, 12, 8, 14, fvc=76, peso=82.0),
            _sub(3, 12, 7, 12, fvc=64, peso=81.0),
            _sub(7, 11, 6, 10, svc=55, peso=79.5),
        ],
    },
    "C": {
        "alias": "Persona C",
        "descripcion": "Progresión lenta",
        "edad": 49, "meses_inicio_primera": 40,
        "visitas": [
            _sub(0, 12, 8, 18, fvc=98, peso=64.0),
            _sub(4, 12, 8, 17, fvc=96, peso=64.2),
        ],
    },
    "D": {
        "alias": "Persona D",
        "descripcion": "Datos incompletos: sin fecha de inicio, sin capacidad vital y falta un ítem motor",
        "edad": 61, "meses_inicio_primera": None,
        "visitas": [
            _it(0, _items(4, 3, 3, 3, 3, None, 3, 2, 2, 3, 4, 4), peso=58.0),
        ],
    },
    "E": {
        "alias": "Persona E",
        "descripcion": "Consta ventilación (Q12 ≤ 3) en la tercera visita",
        "edad": 72, "meses_inicio_primera": 22,
        "visitas": [
            _it(0, _items(4, 4, 3, 2, 2, 2, 3, 2, 2, 3, 3, 4), fvc=66, peso=75.0),
            _it(2, _items(4, 4, 3, 2, 2, 2, 2, 2, 1, 2, 2, 4), fvc=58, peso=73.5),
            _it(5, _items(3, 4, 3, 1, 2, 1, 2, 1, 1, 2, 1, 3), fvc=49, peso=72.0),
        ],
    },
}

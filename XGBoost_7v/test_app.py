"""Pruebas del adaptador de la app (app/motor.py) y prueba de humo de la interfaz Streamlit."""
import copy
import json
import sys
import unittest

import numpy as np

from predict import FEATURES, LABELS, ROOT

sys.path.insert(0, str(ROOT / "app"))
import ejemplos  # noqa: E402
import motor  # noqa: E402


def visita(mes, **kw):
    v = {"mes": mes, "fuente": "subescalas", "bulbar": 10, "respiratoria": 7, "motora": 14,
         "fvc": None, "svc": None, "peso": None, "gastrostomia": False, "ventilacion": False}
    v.update(kw)
    return v


def persona(*visitas, edad=60, m0=12):
    return {"alias": "prueba", "edad": edad, "meses_inicio_primera": m0, "visitas": list(visitas)}


class TestAdaptador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modelo = motor.cargar_modelo()

    def test_referencia(self):
        esperado = json.loads((ROOT / "expected.json").read_text())
        ejemplo = json.loads((ROOT / "example.json").read_text())
        filas = motor.calcular(self.modelo, ejemplos.EJEMPLOS["REF"])
        self.assertEqual(filas[-1]["entrada"], {k: float(v) for k, v in ejemplo.items()})
        pred = filas[-1]["pred"]
        for h in (3, 6, 12):
            np.testing.assert_allclose([pred["horizontes"][h][k] for k in LABELS],
                                       [esperado[f"{h}m"][k] for k in LABELS], atol=1e-6)
        self.assertEqual(pred["etiqueta_6m"], esperado["clase_experimental_6m"])

    def test_curvas_y_horizontes(self):
        for p in ejemplos.EJEMPLOS.values():
            for f in motor.calcular(self.modelo, p):
                if f["pred"] is None:
                    continue
                c = f["pred"]["curva"]
                self.assertEqual(c.shape, (12, 5))
                np.testing.assert_allclose(c.sum(1), 1, atol=1e-6)
                self.assertTrue(np.all(np.diff(c[:, 1:], axis=0) >= -1e-12))
                for h in (3, 6, 12):
                    np.testing.assert_allclose(c[h - 1], [f["pred"]["horizontes"][h][k] for k in LABELS],
                                               atol=1e-9)

    def test_subescalas_y_ausencias(self):
        items = {f"q{i}": 3 for i in range(1, 13)}
        self.assertEqual(motor.subescalas(items), {"bulbar": 9, "respiratoria": 6, "motora": 15})
        items["q5"] = None   # Q5 no forma parte de la motora
        items["q12"] = None  # Q12 no forma parte de la respiratoria
        self.assertEqual(motor.subescalas(items), {"bulbar": 9, "respiratoria": 6, "motora": 15})
        items["q7"] = None
        self.assertEqual(motor.subescalas(items), {"bulbar": 9, "respiratoria": 6, "motora": None})

    def test_ausente_no_es_cero(self):
        p = persona(visita(0, bulbar=None), m0=None, edad=None)
        e = motor.entradas_por_visita(p)[0]["entrada"]
        for k in ("edad", "meses_inicio", "bulbar", "vc", "cambio_peso"):
            self.assertIsNone(e[k])
        self.assertIsNotNone(motor.calcular(self.modelo, p)[0]["pred"])

    def test_visita_vacia(self):
        p = persona(visita(0, bulbar=None, respiratoria=None, motora=None), m0=None, edad=None)
        f = motor.calcular(self.modelo, p)[0]
        self.assertIsNone(f["pred"])
        self.assertTrue(f["error"])

    def test_meses_inicio(self):
        e = motor.entradas_por_visita(persona(visita(0), visita(4.5), m0=12))
        self.assertEqual([x["entrada"]["meses_inicio"] for x in e], [12.0, 16.5])

    def test_cambio_peso(self):
        p = persona(visita(0, peso=80.0), visita(1, peso=None), visita(2, peso=75.2),
                    visita(5, peso=None), visita(6, peso=50.0))
        e = [x["entrada"]["cambio_peso"] for x in motor.entradas_por_visita(p)]
        self.assertEqual(e[0], 0.0)
        self.assertEqual(e[1], 0.0)          # peso de hace 30 días, dentro de 60
        self.assertAlmostEqual(e[2], -6.0)
        self.assertIsNone(e[3])              # último peso hace 91 días: caducado
        self.assertIsNone(e[4])              # cambio de -37,5 %: fuera de ±30 %
        sin_ref = persona(visita(0), visita(2))
        self.assertIsNone(motor.entradas_por_visita(sin_ref)[1]["entrada"]["cambio_peso"])

    def test_prioridad_fvc_svc_y_caducidad(self):
        p = persona(visita(0, fvc=80.0, svc=90.0), visita(2, svc=70.0), visita(3.5, svc=60.0),
                    visita(7, fvc=None, svc=None))
        e = motor.entradas_por_visita(p)
        self.assertEqual(e[0]["entrada"]["vc"], 80.0)   # FVC antes que SVC
        self.assertEqual(e[1]["entrada"]["vc"], 80.0)   # FVC de hace 61 días sigue vigente
        self.assertEqual(e[2]["entrada"]["vc"], 60.0)   # FVC de hace 107 días: se usa SVC
        self.assertIn("SVC", e[2]["origen"]["vc"])
        self.assertIsNone(e[3]["entrada"]["vc"])        # SVC de hace 107 días: caducada
        fuera = persona(visita(0, fvc=5.0, svc=50.0))
        self.assertEqual(motor.entradas_por_visita(fuera)[0]["entrada"]["vc"], 50.0)

    def test_elegibilidad(self):
        casos = [dict(gastrostomia=True), dict(ventilacion=True),
                 dict(fuente="items", items={"q3": 1}), dict(fuente="items", items={"q5b": True}),
                 dict(fuente="items", items={"q12": 3})]
        for kw in casos:
            p = persona(visita(0), visita(3, **kw), visita(6))
            filas = motor.calcular(self.modelo, p)
            self.assertIsNotNone(filas[0]["pred"], kw)
            self.assertEqual([f["elegible"] for f in filas], [True, False, False], kw)
            self.assertTrue(all(f["pred"] is None for f in filas[1:]), kw)
            self.assertEqual(filas[2]["desde_mes"], 3)
        ok = persona(visita(0, fuente="items", items={"q3": 2, "q12": 4}))
        self.assertTrue(motor.calcular(self.modelo, ok)[0]["elegible"])

    def test_visita_futura_no_cambia_anteriores(self):
        for p in ejemplos.EJEMPLOS.values():
            antes = motor.calcular(self.modelo, p)
            q = copy.deepcopy(p)
            q["visitas"].append(visita(max(v["mes"] for v in p["visitas"]) + 3, peso=40.0,
                                       fvc=30.0, gastrostomia=True))
            despues = motor.calcular(self.modelo, q)
            for a, b in zip(antes, despues):
                self.assertEqual(a["entrada"], b["entrada"])
                self.assertEqual(a["elegible"], b["elegible"])
                if a["pred"] is not None:
                    np.testing.assert_array_equal(a["pred"]["curva"], b["pred"]["curva"])

    def test_resumen_y_reparto(self):
        probs = dict(zip(LABELS, [0.355, 0.186, 0.275, 0.121, 0.063]))
        self.assertAlmostEqual(motor.ventilacion_antes_o_a_la_vez(probs), 0.396)
        self.assertEqual(sum(motor.reparto_100(probs).values()), 100)

    def test_claves(self):
        self.assertEqual(motor.FEATURES, FEATURES)
        for p in ejemplos.EJEMPLOS.values():
            for f in motor.entradas_por_visita(p):
                self.assertEqual(list(f["entrada"]), FEATURES)
                self.assertTrue(all(v is None or type(v) is float for v in f["entrada"].values()))


class TestInterfaz(unittest.TestCase):
    def test_humo(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:
            self.skipTest("Streamlit no instalado (requirements-app.txt)")
        at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=60).run()
        self.assertFalse(at.exception, at.exception)
        texto = " ".join(m.value for m in at.markdown)
        self.assertNotIn("logit", texto.lower())
        for pid in ejemplos.EJEMPLOS:
            at.session_state["sel"] = pid
            at.run()
            self.assertFalse(at.exception, (pid, at.exception))

    def _app(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:
            self.skipTest("Streamlit no instalado (requirements-app.txt)")
        return AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=60).run()

    def test_cuestionario_completo(self):
        at = self._app()
        for _ in range(13):
            radio = next(r for r in at.radio if r.key and r.key.startswith("cq_"))
            radio.set_value(0).run()
            next(b for b in at.button if b.key and b.key.startswith("sig_")).click().run()
            self.assertFalse(at.exception, at.exception)
        self.assertTrue(any("Respuestas completas" in s.value for s in at.success))
        n = len(at.session_state["pacientes"]["REF"]["visitas"])
        next(b for b in at.button if b.key == "cadd_REF").click().run()
        self.assertFalse(at.exception, at.exception)
        visitas = at.session_state["pacientes"]["REF"]["visitas"]
        self.assertEqual(len(visitas), n + 1)
        self.assertEqual(visitas[-1]["fuente"], "cuestionario")

    def test_alta_vacia_y_con_antecedente(self):
        at = self._app()
        boton = next(b for b in at.button if "alta" in (b.key or "") or b.label == "Guardar visita")
        boton.click().run()
        self.assertTrue(any("vacía" in e.value for e in at.error))
        self.assertEqual(len(at.session_state["pacientes"]), len(ejemplos.EJEMPLOS))
        campos = [n for n in at.number_input if n.label.startswith("Bulbar")]
        campos[0].set_value(9)
        next(c for c in at.checkbox if c.key == "v_alta").check()
        next(b for b in at.button if b.label == "Guardar visita").click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(len(at.session_state["pacientes"]), len(ejemplos.EJEMPLOS) + 1)
        self.assertTrue(any("consta asistencia ventilatoria" in w.value for w in at.warning))


if __name__ == "__main__":
    unittest.main()

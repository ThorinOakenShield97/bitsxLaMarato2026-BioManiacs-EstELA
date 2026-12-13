# web/model — Exportación del modelo final para el portal web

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

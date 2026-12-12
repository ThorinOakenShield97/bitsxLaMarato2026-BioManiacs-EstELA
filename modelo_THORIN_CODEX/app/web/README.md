# Portal web Codex (prototipo)

Interfaz web estática en castellano y catalán para explorar el flujo de visita compartida. Está separada de `app/streamlit_app.py`; esta app no reemplaza todavía la versión de referencia.

El portal carga `results/modelo_final_coeficientes.json`, una copia byte a byte del archivo agregado `modelo_FINAL/results/modelo_coeficientes.json`. Se eligió el modelo final acordado por el equipo (base David, con respaldo L2 de Codex disponible si MNLogit no converge; los bloques de variables candidatos de Zhip no superaron el criterio de ablación). La carpeta `modelo_FINAL/` no se modifica. Si se actualizan sus coeficientes, habrá que copiar el nuevo archivo y verificar de nuevo la paridad.

## Ejecutar en local

Desde la carpeta `modelo_THORIN_CODEX/`:

```bash
python3 -m http.server 8000
```

Abre <http://localhost:8000/app/web/>. El servidor estático sirve la interfaz y el archivo agregado `results/modelo_coeficientes.json`; los datos que se introducen no se envían en solicitudes ni se guardan en almacenamiento local o cookies. Al cerrar o recargar la pestaña se pierden.

## Estado y limitaciones

- El cálculo JavaScript es un primer port del diseño del predictor final y deriva variables desde visitas introducidas.
- **Aún no se ha verificado la paridad numérica** con `modelo_FINAL/app/motor.py` en casos de referencia. Los resultados son solo para desarrollo y no deben usarse para decisiones clínicas ni presentarse como una demo validada.
- La app usa fechas de visita para calcular meses transcurridos y pendientes. El clínico debe introducir subescalas y capacidad vital tal como constan en la evaluación, en unidades compatibles con el modelo.
- `Q3`, `Q5b` y `R3` se usan para comprobar criterios operativos de eventos de PRO-ACT; no son reglas de necesidad clínica.
- El resumen imprimible se genera con la función de impresión del navegador. La app no crea ni almacena archivos automáticamente.

La hoja de ruta está en [`../../docs/ruta_implementacion_portal_web.md`](../../docs/ruta_implementacion_portal_web.md).

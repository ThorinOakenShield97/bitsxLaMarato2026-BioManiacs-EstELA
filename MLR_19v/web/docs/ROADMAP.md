# ROADMAP — Portal web (bitsxLaMarató 2026, reto 1 ELA)

Plazo duro: el hacking termina el **domingo 13/12 a las 12:00**; DemoFair a las 13:30.
**Decisión React o Streamlit: domingo a las 09:00.** Si el React no cumple los criterios
de la fase 1 y 2, se presenta Streamlit (`modelo_FINAL/app/`).

Prioridades: **P0** imprescindible · **P1** muy recomendable · **P2** si sobra tiempo.

---

## Fase 0 — Exportación desde Python (Claude Code) · sábado ~16:30 · P0
Entregables en `modelo_FINAL/web/model/` y `modelo_FINAL/web/docs/MODEL_SPEC.md` definitivo.

Criterios de aceptación:
- `modelo_web.json` con variables, escalas, coeficientes, horizonte, indicadores, reglas, avisos y sha256.
- ≥ 60 pacientes golden sintéticos con todos los intermedios; `motor.py` y `src/03` coinciden.
- `resultados/` solo con agregados (n ≥ 20 por grupo); `demo/` y `textos/` (es/ca).
- MODEL_SPEC sin ningún `[VERIFICAR F0]` pendiente.

## Fase 1 — Proyecto y motor en TypeScript (Codex) · sábado ~19:30 · P0
- Proyecto Vite + React + TS + Tailwind + shadcn/ui + Vitest en `modelo_FINAL/web/`.
- `src/engine/` completo según MODEL_SPEC §4–§11.
- Tests golden (todos los intermedios) y de propiedades (S + ΣCIF = 1, monotonía, no aplica).

Criterios de aceptación:
- `npm run test:engine`: 100 % de los golden dentro de **1e-9** en cada valor intermedio.
- Motor sin dependencias de React/DOM; API pública documentada.
- Coeficientes leídos solo del JSON; el pie de la app puede mostrar versión y sha256.

## Fase 2 — Núcleo de la aplicación · sábado ~23:30 · P0
1. Formulario clínico (ítems o subescalas + total), validación Zod, cálculo automático de
   derivadas, gestión de varias visitas.
2. Panel de **calidad de los datos** (ausentes, fuera de rango, datos antiguos, pendientes no
   calculables, no aplica).
3. Predicción a 3/6/12 meses y **curvas de incidencia acumulada** (4 causas + sin evento).
4. Indicador P(respiración antes o a la vez).
5. **Vista profesional** y **vista paciente/familia** con **pictograma de 100 personas**.
6. **Evolución longitudinal**: predicción recalculada en cada visita.
7. **Modo demostración** con pacientes sintéticos y guion.
8. Castellano completo.

Criterios: flujos completos con los pacientes demo; sin errores en consola; build de producción
funciona offline al abrir `dist/` servido localmente; test:engine sigue en verde.

## Fase 3 — Valor añadido · domingo ~08:00 · P1
1. **Explicación de cambios entre visitas** (MODEL_SPEC §10.2), solo con dos visitas válidas.
2. **Comparación entre perfiles** clínicos (escenarios, con aviso de asociación no causal).
3. **Panel científico interactivo**: flujo, calibración, AUC con IC, subgrupos, Lizio, ablación,
   sensibilidad, voz, evento siguiente (descriptivo), validación (o "pendiente").
4. **Curvas de decisión y tablas por umbral**, solo en "vista profesional de investigación".
5. **Informe imprimible** (CSS de impresión → PDF desde el navegador).
6. Catalán completo.

Criterios: todas las cifras salen de `model/resultados/`; avisos visibles donde correspondan.

## Fase 4 — Pulido y decisión · domingo 09:00 · P0
- Accesibilidad (teclado, lector de pantalla, contraste, objetivos ≥ 44 px), móvil y tableta.
- Prueba de humo Playwright del modo demostración.
- Despliegue estático (p. ej., GitHub Pages) o ejecución local para la demo.
- **Decisión React o Streamlit** según los criterios de las fases 1 y 2.

## Fase 5 — Si sobra tiempo · P2
- PWA instalable y funcionamiento offline completo.
- Guardar y cargar visitas en archivo local (exportación explícita).
- Página de verificación que ejecuta los golden en el navegador.

## Riesgos y mitigación
| Riesgo | Mitigación |
|---|---|
| El motor no cuadra con Python | Golden con intermedios; parar todo hasta que pase |
| Falta algo en el JSON | Pedirlo a la fase 0, no calcularlo en TS |
| Se acaba el tiempo | Streamlit congelado como plan B; P1/P2 son recortables |
| Diseño cambia mucho | Motor y contenido separados de la UI |

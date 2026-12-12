# AGENTS.md — Instrucciones permanentes para el portal web (Codex)

Ámbito: carpeta `modelo_FINAL/web/`. Proyecto del reto 1 de bitsxLaMarató 2026 (IDIBELL):
predicción de gastrostomía, VNI y muerte como riesgos competitivos en ELA.

## Lee antes de hacer nada
1. `modelo_FINAL/web/docs/MODEL_SPEC.md` — matemática exacta del modelo (fuente de verdad del motor).
2. `modelo_FINAL/web/docs/PORTAL_WEB_SPEC.md` — especificación funcional y técnica.
3. `modelo_FINAL/web/docs/ROADMAP.md` — fases, prioridades y criterios de aceptación.
4. `modelo_FINAL/web/model/README.md` — qué contiene cada archivo exportado desde Python.
5. `AGENT_CONTEXT.md` (raíz) — contexto científico y decisiones del equipo.

## Reglas absolutas
1. **Equivalencia matemática primero.** El motor (`src/engine/`) debe reproducir los vectores
   golden de `model/golden/` con tolerancia **1e-9** en todos los valores intermedios y finales.
   Ninguna funcionalidad de interfaz se considera terminada si `npm run test:engine` falla.
2. **No inventes** fórmulas, coeficientes, variables, umbrales ni predicciones. Todo número del
   modelo sale de `model/modelo_web.json`; todo resultado científico, de `model/resultados/`.
   Ningún coeficiente escrito a mano en el código.
3. **`modelo_FINAL/web/model/` es de solo lectura.** Lo genera `modelo_FINAL/src/export_web.py`.
   Si falta algo, para y pídelo; no lo calcules tú.
4. **No toques nada fuera de `modelo_FINAL/web/`**: ni Python, ni `modelo_FINAL/app/` (Streamlit,
   plan B), ni las carpetas de otros modelos, ni `Datasets/`.
5. **Privacidad:** sin servidor, sin base de datos, sin cuentas, sin analítica, sin llamadas de
   red en tiempo de ejecución, sin fuentes ni CDN externos. Los datos clínicos solo viven en la
   memoria de la sesión; nada en `localStorage`/`IndexedDB` salvo exportación explícita a archivo
   por el usuario.
6. **Ningún dato real de pacientes** en el código, los tests ni la demo: solo pacientes sintéticos
   de `model/demo/` y `model/golden/`.
7. **Lenguaje clínico prudente:** probabilidades como frecuencias ("de cada 100 personas…");
   nunca órdenes clínicas; los escenarios son comparaciones de perfiles, no efectos causales; el
   evento siguiente es descriptivo poblacional; horizonte máximo 12 meses.
8. **El motor no depende de la interfaz.** `src/engine/` es TypeScript puro (sin React, sin DOM,
   sin estado global). La interfaz solo usa la API pública del motor. Debe poder rehacerse la
   interfaz entera sin tocar el motor.

## Arquitectura (resumen)
- `src/engine/` — motor puro: derivación de variables, diseño, predictor lineal, softmax, CIF,
  avisos, contribuciones, cambios entre visitas. API pública en `src/engine/index.ts`.
- `src/domain/` — tipos y esquemas Zod de entradas (visitas, paciente) y validación.
- `src/content/` — carga tipada de `model/resultados/`, `model/demo/`, `model/textos/`.
- `src/features/` — pantallas y componentes por funcionalidad.
- `src/ui/` — componentes visuales reutilizables (tema intercambiable).
- `src/i18n/` — castellano (`es`) y catalán (`ca`).
- `tests/` — `engine/` (golden y propiedades), `ui/` (componentes), `e2e/` (Playwright, humo).

## Comandos
- `npm install` · `npm run dev` · `npm run build` · `npm run preview`
- `npm run test:engine` (golden, obligatorio) · `npm run test` · `npm run test:e2e`
- `npm run lint` · `npm run typecheck`

## Antes de dar una tarea por terminada
- `npm run typecheck`, `npm run lint` y `npm run test:engine` sin errores.
- Sin textos visibles sin traducir (es/ca).
- Accesibilidad básica: navegable con teclado, etiquetas en formularios, contraste suficiente,
  objetivos táctiles ≥ 44 px.
- Resume en la respuesta qué has cambiado y qué queda pendiente.

## Git
- No hagas `push` ni reescribas historial. Commits pequeños y descriptivos solo si el usuario lo pide.
- Nunca añadas al repo `.parquet`, `.pkl`, `.npz`, datos de `Datasets/` ni `Marenostrum_password`.

## Si dudas
Para y pregunta. Es preferible una funcionalidad menos que un número incorrecto.

Vas a desarrollar el portal web clínico del reto 1 de bitsxLaMarató 2026 (ELA, IDIBELL) en
modelo_FINAL/web/. Antes de escribir código, lee en este orden:
modelo_FINAL/web/AGENTS.md, web/docs/MODEL_SPEC.md, web/docs/PORTAL_WEB_SPEC.md,
web/docs/ROADMAP.md y web/model/README.md. Node.js y npm ya están instalados.

Empieza por la FASE 1 del ROADMAP y no pases a la interfaz hasta cumplirla:
1. Crea el proyecto Vite + React + TypeScript dentro de modelo_FINAL/web/ sin borrar ni modificar
   model/, docs/ ni AGENTS.md (si el generador no admite una carpeta con contenido, créalo en una
   temporal y mueve los archivos). Configura Tailwind, shadcn/ui, Vitest, ESLint y los scripts
   npm de AGENTS.md (incluido test:engine).
2. Implementa src/engine/ en TypeScript puro siguiendo MODEL_SPEC.md y leyendo todo de
   model/modelo_web.json (sin coeficientes escritos a mano), con la API de PORTAL_WEB_SPEC §4.1.
3. Escribe tests/engine/ que carguen TODOS los casos de model/golden/ y comparen cada valor
   intermedio (derivadas, vector de diseño, η, p, S, CIF, P(respiración antes o a la vez), avisos y
   contribuciones) con tolerancia 1e-9, más los tests de propiedades de PORTAL_WEB_SPEC §9.
4. Ejecuta npm run typecheck, npm run lint y npm run test:engine hasta que todo pase.

Antes de programar, dame un plan breve (10 líneas) y espera mi OK. Al terminar la fase 1,
informa: nº de casos golden, nº de valores comparados, diferencia máxima encontrada, y cualquier
punto de MODEL_SPEC que te haya parecido ambiguo (no lo resuelvas por tu cuenta: pregúntame).
Después continuaremos con la fase 2.

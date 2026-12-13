# PORTAL_WEB_SPEC — Especificación del portal web clínico de ELA

Proyecto: bitsxLaMarató 2026 · Reto 1 (IDIBELL) · "Menjar i respirar amb seguretat".
Ubicación: `modelo_FINAL/web/`. Documentos relacionados: `MODEL_SPEC.md`, `ROADMAP.md`, `AGENTS.md`.

---

## 1. Propósito

Herramienta de **apoyo a la decisión compartida** para neurólogos, pacientes y familias.
En cada visita estima qué llegará antes en los próximos 12 meses —gastrostomía, VNI, ambas
o muerte— y, sobre todo, la probabilidad de que **la respiración se deteriore antes o a la
vez que la nutrición** (situación en la que conviene plantear antes la gastrostomía, según
la guía EAN 2024).

Es un **prototipo de investigación**: entrenado en PRO-ACT (ensayos clínicos), validación
interna; no es un producto sanitario ni sustituye el criterio clínico.

## 2. Principios
1. **Exactitud:** reproduce el modelo de Python con diferencias < 1e-9 (vectores golden).
2. **Privacidad por diseño:** todo en el navegador; ningún dato sale del dispositivo ni se guarda
   sin acción explícita del usuario.
3. **Honestidad científica:** solo lo que el modelo respalda; límites y avisos visibles.
4. **Comprensibilidad:** frecuencias naturales y pictogramas para pacientes; detalle técnico
   para profesionales.
5. **Interfaz intercambiable:** el diseño se puede rehacer sin tocar motor ni contenidos.
6. **Accesibilidad para ELA:** objetivos grandes, teclado, lectores de pantalla, alto contraste.

## 3. Stack
React + TypeScript + Vite · Tailwind CSS + shadcn/ui · Lucide React · Recharts (gráficos;
pictograma en SVG propio) · React Hook Form + Zod · i18next (es/ca) · Vitest · Playwright (humo).
Motion opcional y mínimo. Sin D3. PWA en P2. Sin backend, sin analítica, sin recursos externos.

## 4. Arquitectura

```
modelo_FINAL/web/
  model/            ← SOLO LECTURA (generado por src/export_web.py)
    modelo_web.json   golden/   resultados/   demo/   textos/   README.md
  docs/             ← MODEL_SPEC.md, PORTAL_WEB_SPEC.md, ROADMAP.md
  AGENTS.md
  src/
    engine/         ← TS puro, determinista, sin React/DOM
    domain/         ← tipos y esquemas Zod
    content/        ← carga tipada de model/resultados, demo y textos
    state/          ← estado de sesión (paciente, visitas, vista, idioma)
    features/       ← pantallas: inicio, formulario, prediccion, familia, evolucion,
                       comparacion, calidad, cientifico, decision, informe, demo
    ui/             ← componentes visuales y tema
    i18n/           ← es.json, ca.json
  tests/            ← engine/ (golden, propiedades), ui/, e2e/
```

Regla de dependencias: `features → state/content/engine/ui`; `engine` no importa nada de la app.
El tema visual se concentra en `ui/` y tokens de Tailwind para poder rediseñar sin tocar lógica.

### 4.1 API pública del motor (`src/engine/index.ts`)
Orientativa; los tipos exactos se definen en la fase 1 a partir de MODEL_SPEC y del JSON.

```ts
loadModel(json: unknown): Model                              // valida esquema y sha256
deriveFeatures(model, patient, visits, landmarkIndex): DerivedFeatures
checkApplicability(model, visit): Applicability              // §3 MODEL_SPEC
buildDesign(model, derived): DesignVector                    // nombres + valores
predict(model, patient, visits, landmarkIndex): Prediction   // η, p(s), S(s), CIF(H), avisos
predictAllVisits(model, patient, visits): Prediction[]       // evolución longitudinal
contributions(model, prediction, cause, horizon): Contribution[]       // vs referencia
explainChange(model, predA, predB, cause, horizon): ChangeExplanation  // MODEL_SPEC §10.2
dataQuality(model, patient, visits): QualityReport
```

`Prediction` incluye todos los intermedios (para depurar y para comparar con golden).

## 5. Modelo de datos de entrada

- **Paciente:** id local (aleatorio, nunca un identificador real), edad en la primera visita,
  sexo, sitio de inicio, fecha de inicio (opcional), origen de los datos (clínico / autoinforme).
- **Visita:** fecha; 12 ítems del ALSFRS-R **o** subescalas bulbar y respiratoria + total;
  capacidad vital % y tipo (FVC/SVC); peso (kg).
- Validación con Zod: rangos de MODEL_SPEC §4; errores claros e internacionalizados.

## 6. Funcionalidades

Prioridad: **P0** imprescindible · **P1** recomendable · **P2** opcional.

### 6.1 Inicio (P0)
Qué hace la herramienta, para quién, qué no hace, aviso de prototipo, acceso a modo demostración,
a introducir un paciente y al panel científico. Versión y sha256 del modelo en el pie.

### 6.2 Formulario clínico inteligente (P0)
- Modo rápido (profesional): ítems o subescalas + total, capacidad vital, peso.
- Modo conversacional (P1): una pregunta del ALSFRS-R por pantalla, opciones grandes, textos de
  `model/textos/` con el aviso "redacción simplificada; no es la versión validada" y aviso de
  autoinforme.
- Cálculo automático y visible de derivadas (bulbar, respiratoria, ΔFS, pendientes, % de peso,
  tiempo desde el inicio).
- Varias visitas por paciente (añadir, editar, borrar).

### 6.3 Panel de calidad de los datos (P0)
Lista por visita: datos ausentes e imputados, fuera de rango (p1–p99), datos antiguos (capacidad
vital > 90 d, peso > 60 d), pendientes no calculables, ΔFS ausente (aviso de fiabilidad VNI),
"el modelo no aplica". Cada aviso con explicación breve y su efecto.

### 6.4 Predicción (vista profesional) (P0)
- Tabla 3/6/12 meses: sin evento, solo gastrostomía, solo VNI, ambos, muerte.
- **Curvas de incidencia acumulada** H = 1..12 (apiladas o separadas, con S(H)).
- Indicador **P(respiración antes o a la vez)** con colores según umbrales configurables
  (por defecto 20 % y 30 %) y la nota de que el beneficio neto del modelo es mayor entre el
  12 % y el 50 % a 12 meses (cifra leída de `resultados/`).
- **Contribuciones** frente al paciente de referencia (log-odds; MODEL_SPEC §10.1).
- Avisos aplicables.

### 6.5 Vista paciente y familia (P0)
- **Pictograma de 100 personas** por horizonte (6 y 12 meses), con colores por causa y leyenda.
- Frases en frecuencias: "de cada 100 personas en una situación parecida, unas N…".
- Si P(respiración antes o a la vez) supera el umbral: "conviene hablar pronto con el equipo
  sobre la gastrostomía". Nunca órdenes clínicas.
- Lenguaje sencillo, sin decimales innecesarios; letra grande.

### 6.6 Evolución longitudinal (P0)
Gráfico de bulbar, respiratoria y capacidad vital por visita, y de la predicción recalculada en
cada visita (P(respiración antes o a la vez) y CIF a 12 m por causa).

### 6.7 Explicación de cambios entre visitas (P1)
Solo entre dos visitas válidas (MODEL_SPEC §10.2): cambio total de probabilidad y las variables
que más contribuyeron en log-odds, en una frase ("el riesgo de VNI ha subido sobre todo por la
caída de la capacidad vital"). Si una visita no es válida, no se muestra.

### 6.8 Comparación entre perfiles clínicos (P1)
Dos o tres perfiles lado a lado (p. ej., el actual y uno modificado con deslizadores). Aviso fijo:
"comparación de perfiles; no indica el efecto de un tratamiento".

### 6.9 Panel científico interactivo de validación (P1)
Con datos de `model/resultados/`: diagrama de flujo de pacientes; calibración por deciles (6/12 m);
AUC con IC; subgrupos; comparación con Lizio (AUC, calibración, Brier); ablación de variables;
sensibilidad de la ventana de muerte; voz (resultado negativo); evento siguiente (descriptivo);
validación interna-externa (o "pendiente"); limitaciones y referencias.

### 6.10 Curvas de decisión y análisis por umbrales (P1)
**Solo** en la "vista profesional de investigación" (conmutador explícito). Beneficio neto por
umbral 5–50 % frente a "todos", "ninguno" y la regla simple; tabla "por cada 100 pacientes" al
umbral elegido. Aviso: análisis poblacional retrospectivo, no recomendación individual.

### 6.11 Informe imprimible (P1)
Página con CSS de impresión: datos de la visita, calidad de datos, predicción, pictograma,
avisos, limitaciones y versión del modelo. Se guarda como PDF desde el navegador.

### 6.12 Modo demostración para el jurado (P0)
Pacientes sintéticos de `model/demo/` precargados; guion paso a paso (p. ej., inicio espinal con
bulbar conservada y caída de capacidad vital → riesgo respiratorio alto); botón "reiniciar";
etiqueta visible "datos sintéticos".

### 6.13 Idiomas (P0 castellano, P1 catalán)
Todos los textos en `i18n/`; textos clínicos desde `model/textos/`.

### 6.14 Opcionales (P2)
PWA offline; guardar/cargar visitas en archivo local; página de verificación de golden.

## 7. Funcionalidades NO permitidas
Predicción individual del segundo evento; horizontes > 12 meses; trayectorias futuras de
ALSFRS-R/capacidad vital/peso; voz; recomendaciones de tratamiento; efectos causales;
almacenamiento remoto; cuentas; pacientes reales.

## 8. Textos obligatorios
- Pie fijo: "Prototipo de investigación. Entrenado con pacientes de ensayos clínicos (PRO-ACT);
  validación interna. Apoyo a la decisión compartida; no sustituye el criterio clínico."
- Escenarios: "Comparación de perfiles; no es el efecto de una intervención."
- Evento siguiente: "Cifras de la población estudiada; no es una predicción para este paciente."
- Eventos: "Gastrostomía y VNI se refieren a tratamientos recibidos, no a la necesidad clínica."
- Referencias: PRO-ACT (Atassi 2014), Lizio 2026, Roche 2012 (King's), Dubbioso 2024 (VOC-ALS),
  guía EAN 2024; las citas completas vienen de `model/textos/`.

## 9. Calidad y pruebas
- **Motor:** golden con todos los intermedios a 1e-9; propiedades (S + ΣCIF = 1 ± 1e-12,
  monotonía, no aplica sin predicción, avisos esperados); casos límite de ventanas.
- **Contenido:** cada cifra mostrada se lee de `model/` (test que falle si hay números mágicos
  en los componentes de resultados).
- **UI:** tests de componentes clave; Playwright de humo del modo demostración.
- **Accesibilidad:** teclado, roles ARIA, contraste AA, objetivos ≥ 44 px.
- **Privacidad:** sin peticiones de red en ejecución (test que lo compruebe en e2e).

## 10. Rendimiento y despliegue
Carga inicial ligera (JSON del modelo incluido en el bundle); cálculo instantáneo (< 50 ms por
paciente). Despliegue estático (GitHub Pages u otro) **solo desde un repo sin datos ni secretos**;
para la demo basta `npm run build && npm run preview`.

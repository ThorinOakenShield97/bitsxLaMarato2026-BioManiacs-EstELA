Lee AGENT_CONTEXT.md y modelo_DAVID_CLAUDE_OPUS/docs/comparacion_modelos.md.
Vamos a construir el MODELO FINAL del equipo combinando los tres modelos, en una carpeta nueva
modelo_FINAL/ en la raíz, con la misma estructura: src/, data/processed/ (ignorado por git),
results/, docs/, app/, tests/.
Puedes LEER las carpetas de David, Thorin y zhip (incluidos sus archivos locales); no modifiques
ninguna. Base: el pipeline de modelo_DAVID_CLAUDE_OPUS, copiado a modelo_FINAL/ con rutas
relativas a su propia ubicación (Path(__file__)). Los datos siguen en ../Datasets/.
Antes de programar, dame el plan en 5-10 líneas con estimación de tiempo y espera mi OK.
Objetivo: terminar hacia las 16:00.

Fase 1 – Variables de zhip para la VNI, fijadas ANTES de ver resultados:
- R1 (disnea) y R2 (ortopnea) por separado, en lugar de la subescala respiratoria;
- pendiente respiratoria de los últimos 3 meses;
- total del ALSFRS-R;
- fuerza de prensión (F_PROACT_HANDGRIPSTRENGTH), con indicador de ausente;
- interacción inicio bulbar × bulbar.
Copia sus definiciones del código de zhip adaptadas a nuestras reglas (solo visitas previas,
ventanas y plausibilidad). Ablación con los MISMOS folds: un bloque se queda solo si mejora el
AUC de solo VNI o de "respiración antes o a la vez" en >= 0,01 (IC de la diferencia por
bootstrap pareado), sin empeorar la gastrostomía ni la calibración, a 6 y 12 meses, y sin ningún
subgrupo con error > 5 puntos.

Fase 2 – Robustez técnica (de Thorin): respaldo L2 si MNLogit no converge (indicándolo en las
salidas) y Brier en la comparación con Lizio.

Fase 3 – Evento siguiente (idea de zhip, con nuestro método): modelos landmark multinomiales para
los estados "ya con gastrostomía" (→ VNI / muerte) y "ya con VNI" (→ gastrostomía / muerte), con
la decisión 7 para la muerte. Solo si hay eventos suficientes (>= 100 por causa); si no, dilo y
no lo hagas.

Fase 4 – Retador: ensemble (media de incidencias acumuladas) de nuestro modelo final y del de zhip
en los pacientes comunes, evaluado con nuestro código. Solo como comparación, no para la app.

Fase 5 – Vuelve a ejecutar calibración, sensibilidad de la ventana de muerte, robustez (subgrupos
y Lizio), utilidad clínica y el test de la app. Genera results/modelo_coeficientes.json (solo
coeficientes, medianas, rangos, avisos y, si existe, los modelos del evento siguiente) para la
app final.

Entrega results/modelo_final.md con: qué se ha cogido de cada modelo y por qué; tabla de
ablación (indicando que comparar varios bloques con la misma CV es algo optimista); comparación
final en la misma población (David original, zhip, final y ensemble) a 6 y 12 meses; y
limitaciones. Añade un README.md en modelo_FINAL/ con el orden de ejecución.
Comprueba que el .gitignore excluye modelo_FINAL/data/, *.parquet y *.pkl, y que nada con datos
por paciente queda en carpetas que git sube. Añade las decisiones nuevas al final de
AGENT_CONTEXT.md en una sección "## Modelo final".
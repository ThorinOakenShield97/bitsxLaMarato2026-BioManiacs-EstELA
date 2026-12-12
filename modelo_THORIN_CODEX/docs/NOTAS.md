# Notas de método y decisiones

- Modelo principal de esta carpeta: super-landmarking en tiempo discreto. Cada visita previa al evento es un landmark; la covariable clínica se fija en t0 y el horizonte s = 1..12 modela el riesgo basal. Reloj de enfermedad: meses desde el inicio de síntomas.
- El modelo mensual previo se mantiene como comparador; sus predicciones a 6–12 meses congelan covariables, y por ello infraestiman el deterioro futuro.
- Horizonte elegido por validación cruzada agrupada por paciente: lineal + cuadrático, menor error de calibración que tramos 1–2/3–6/7–12.
- Fuga: las visitas landmark cumplen Q3 > 1 o ausente, Q5b ausente y R3 > 3 o ausente. La primera visita con criterio es evento absorbente; los rebotes posteriores se ignoran.
- Faltantes: imputación con mediana aprendida en train e indicadores de ausencia según la frecuencia. Las variables de evento Q3, Q5b y R3 no entran directamente como predictores.
- Muerte: 30 días como ventana principal; se evalúan también 60 y 90 días. Cambian mucho las muertes atribuidas, pero poco las predicciones de gastro/VNI; ver resultados de sensibilidad.
- MNLogit presentó matrices singulares; respaldo multinomial L2 (`alpha=0.1`) con StandardScaler entrenado dentro de cada fold. En ese respaldo las OR son puntuales y no hay errores estándar/IC/p agrupados.
- Baseline AF-PM: se implementó la ecuación publicada de edad, subescala bulbar y FVC sentado; se evalúa en PRO-ACT solo con FVC disponible y desenlace de primera gastrostomía/empate. La etiqueta y población difieren de la cohorte original, por lo que es una comparación exploratoria, no validación externa. En los 989 landmarks completos, AUC/Brier AF-PM = 0,799/0,081 y super-landmark = 0,801/0,057; AF-PM predijo 15,5 % frente a 6,4 % AJ observada. Fuente: Lizio et al., *BMJ Neurology Open* (2026), Tabla 3, DOI [10.1136/bmjno-2025-001336](https://doi.org/10.1136/bmjno-2025-001336).
- VOC-ALS: el libro disponible tiene columnas `Column-1`… genéricas y una leyenda de variables, pero no predicciones/errores de un modelo de voz validados. No se perturba la subescala bulbar hasta definir el mapeo y evaluar un modelo acústico con separación por participante.
- ASSESS ALL ALS aún requiere descarga para validación externa y comparación con una frecuencia de visitas distinta.

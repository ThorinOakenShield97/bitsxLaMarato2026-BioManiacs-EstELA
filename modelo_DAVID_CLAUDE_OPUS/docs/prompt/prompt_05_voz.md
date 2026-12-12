Lee AGENT_CONTEXT.md (sección Voz). Trabaja solo en modelo_DAVID_CLAUDE_OPUS/.
Datos VOC-ALS en ../Datasets/ (zip): descomprímelo en ../Datasets/voc_als/, FUERA del repo.
Primero explora (archivos, tablas clínicas, tareas de voz, nº de grabaciones por persona,
licencia o condiciones de uso) y dame el plan en 5-10 líneas; espera mi OK.

1. src/07_voz_features.py: extrae de los .wav, con parselmouth (Praat), características simples
   y reproducibles por tarea (vocal /a/ sostenida, sílabas /pa/ /ta/ /ka/): F0 media y desviación,
   jitter, shimmer, HNR, y para las sílabas la velocidad de repetición. Comprueba que coinciden
   con las que trae VOC-ALS. Una fila por persona. Guarda en data/processed/.
2. src/08_voz_modelo.py: pacientes con ELA con subescala bulbar conocida (habla + salivación +
   deglución). Modelo simple e interpretable (ridge; random forest solo como comparación),
   validación cruzada agrupada por persona. Reporta MAE, correlación de Spearman y cuánto acierta
   en bulbar <= 6. Guarda los residuos de CV. Gráfico real frente a predicho.
   Exporta results/modelo_voz.json SOLO con coeficientes, medias y escalado (sin datos de personas).
3. src/09_voz_degradacion.py: en el modelo landmark (mismos folds de 03), sustituye la bulbar del
   landmark por bulbar + ruido muestreado de los residuos de la voz (recortado a 0-12), 20
   repeticiones: AUC y calibración a 6 y 12 meses para solo gastrostomía y "respiración antes o
   a la vez", con media e intervalo.
4. results/voz.md: resultados y una conclusión sencilla sobre cuánto se pierde y para qué sirve.
   Limitaciones: n pequeño, población italiana, un solo momento por persona, grabación con
   móvil en condiciones concretas, sin validación externa.
Si las condiciones de uso de VOC-ALS no permiten publicar un modelo derivado en una app pública,
dímelo antes de exportar modelo_voz.json.
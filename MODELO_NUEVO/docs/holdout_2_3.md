# Diseño de evaluación holdout 2/3–1/3

## Pregunta

¿Qué ROC AUC obtiene el modelo multinomial de riesgos competitivos cuando se ajusta con dos
tercios de los pacientes PRO-ACT y se evalúa en el tercio reservado?

## Procedimiento

1. Partir `subject_id` aleatoriamente con semilla 42 (`test_size=1/3`). Ningún paciente puede
   aparecer en ambos conjuntos.
2. Aprender medianas, moda e indicadores de ausencia solo con pacientes de entrenamiento.
3. Ajustar el MNLogit del modelo final con los registros landmark-mes de entrenamiento; conservar
   el respaldo L2 existente si MNLogit no converge.
4. Evaluar la CIF en la primera visita de cada paciente de test, para evitar que pacientes con más
   visitas pesen más en el AUC primario.
5. Calcular ROC AUC acumulativa a 6 y 12 meses para cada causa que ya reporta el modelo final.
   Casos: evento objetivo en o antes de H. Controles: otra causa competitiva en o antes de H, o
   seguimiento libre de evento hasta H. Censurados antes de H: excluidos del análisis de esa causa.
6. Calcular IC95% percentil con bootstrap de pacientes (1.000 réplicas) y reportar casos,
   controles y n evaluable junto a cada AUC.
7. Calibrar comparando riesgo medio predicho con incidencia acumulada de Aalen–Johansen, además
   del ICI por deciles; calcular Brier IPCW por causa con la curva de censura ajustada solo en
   entrenamiento.
8. Para la matriz/F1 multiclase, usar cinco clases mutuamente excluyentes (sin evento, gastrostomía,
   VNI, ambos, muerte) y asignar la clase con mayor probabilidad entre supervivencia y CIF. Esta
   regla argmax queda fijada antes de evaluar test; F1 por clase y macro-F1 de los cuatro eventos,
   con IC95% bootstrap por paciente. Los censurados antes de H se excluyen, no se etiquetan como
   ausencia del evento; se muestran también sus números.

La forma del horizonte permanece fijada a la forma cuadrática seleccionada en el modelo final; no
se vuelve a seleccionar con el conjunto de validación. Tampoco se recalibra sobre test.

## Interpretación y límites

Es una sola partición aleatoria: el resultado puede cambiar con otra semilla. Un test de un tercio
reduce el tamaño disponible para entrenar y puede dar IC amplios, especialmente para eventos
infrecuentes. La ROC AUC mide ordenamiento, no calibración de probabilidades. La validación
externa en otra cohorte sigue siendo necesaria.

El script reutiliza reglas de `src/03_modelo_landmark.py`; este archivo y todos los recursos
copiados de `modelo_FINAL/` solo se editan dentro de `MODELO_NUEVO/`. No se copia ni versiona
ningún dato de paciente.

## Resultado ejecutado

Con PRO-ACT y semilla 42 se incluyeron 5.152 pacientes (3.434 train; 1.718 test). El AUC de
respiración antes o a la vez fue 0,705 (IC95% 0,664–0,743; 195 casos) a 6 meses y 0,713
(0,680–0,745; 354 casos) a 12 meses. Se añadieron Aalen–Johansen/ICI, Brier IPCW, matriz de
confusión IPCW y F1. Las cifras actualizadas, con tamaños e intervalos, están en
`results/holdout_2_3_auc.md`; JSON agregado en el archivo compañero.

La preparación se ejecutó dentro de `MODELO_NUEVO/`. Los Parquet intermedios contienen datos por
paciente, están ignorados por Git y no deben añadirse al repositorio.

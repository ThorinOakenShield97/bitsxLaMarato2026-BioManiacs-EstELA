# Utilidad clínica: curvas de decisión

Generado por `src/06_utilidad_clinica.py`. Predicciones fuera de fold del modelo landmark (CV 5 folds por paciente; `03_modelo_landmark.py`), landmark = primera visita (5,152 pacientes de la muestra principal).

## Método
- **Beneficio neto** a un umbral pt: NB = P(riesgo >= pt) · [CIF(H | riesgo >= pt) − (1 − CIF(H | riesgo >= pt)) · pt/(1 − pt)]. CIF = incidencia acumulada observada con Aalen-Johansen en ese grupo (respeta la censura y trata las otras causas como riesgos competitivos; no se usa una etiqueta binaria). "Actuar en todos" usa la CIF de toda la muestra; "en ninguno" = 0.
- El umbral pt expresa cuánto pesa una actuación innecesaria frente a una necesaria: actuar a partir de un 20 % equivale a aceptar 4 actuaciones innecesarias por cada una útil (0,20/0,80 = 1/4).
- En la curva, los umbrales donde el grupo "riesgo >= pt" tiene menos de 20 eventos observados se dibujan con línea punteada: son ruido y no deben interpretarse (en este análisis no hay ninguno entre el 5 % y el 50 %).
- Se dice que el modelo es "mejor" solo si su beneficio neto supera al de la mejor alternativa en al menos 0,005 (0,5 pacientes bien atendidos por cada 100); por debajo la diferencia es despreciable.
- **Reglas clínicas simples** (primera visita): (a) bulbar <= 6 o capacidad vital < 50 %; (b) capacidad vital < 50 %. Capacidad vital = FVC% o, si no hay, SVC%.
- **Ojo:** a 6 meses, P(respiración antes o a la vez) y P(solo VNI + ambos) son la misma cantidad, así que la curva del modelo es idéntica en (a) 6 meses y (b); cambian la decisión clínica que se toma y la regla con la que se compara.
- Pacientes sin capacidad vital en la primera visita: 1,311 (25 %). En la regla cuentan como "no cumple" por esa vía; en la regla (a) afecta a 1,226 pacientes (los que además tienen bulbar > 6) y en la (b) a los 1,311. Las tablas se repiten excluyéndolos.

Gráfico: `results/utilidad_curva_decision.png`.

## a) Plantear la gastrostomía ya · 6 meses
Evento: respiración antes o a la vez que la nutrición (VNI sola o con gastrostomía) en 6 meses. Incidencia observada en toda la muestra: 11.7 %.

| Umbral | Beneficio neto modelo | Actuar en todos | Regla clínica | Eventos en el grupo |
|---|---|---|---|---|
| 10 % | 0.0405 | 0.0191 | 0.0057 | 498 |
| 20 % | 0.0195 | -0.1035 | -0.0031 | 245 |
| 30 % | 0.0042 | -0.2611 | -0.0144 | 107 |

El modelo supera en al menos 0,5 pacientes bien atendidos por cada 100 a la mejor alternativa (actuar en todos, en ninguno o la regla) entre umbrales del 7 % y el 28 % (todos con >= 20 eventos en el grupo).

**Por cada 100 pacientes** (todos):

| Estrategia | Se plantea a | De ellos, con el evento | De ellos, sin el evento | Casos que se escapan | Sensibilidad |
|---|---|---|---|---|---|
| Modelo, umbral 10 % | 56 | 9.2 | 46.6 | 2.6 | 78 % |
| Modelo, umbral 20 % | 16 | 4.8 | 11.3 | 7.1 | 40 % |
| Modelo, umbral 30 % | 6 | 2.1 | 3.9 | 9.8 | 17 % |
| Regla: bulbar <= 6 o capacidad vital < 50 % | 8 | 1.3 | 6.3 | 10.4 | 11 % |

**Por cada 100 pacientes, excluyendo a los 1,311 sin capacidad vital:**

| Estrategia | Se plantea a | De ellos, con el evento | De ellos, sin el evento | Casos que se escapan | Sensibilidad |
|---|---|---|---|---|---|
| Modelo, umbral 10 % | 58 | 9.9 | 48.3 | 2.2 | 82 % |
| Modelo, umbral 20 % | 19 | 5.6 | 13.0 | 6.7 | 46 % |
| Modelo, umbral 30 % | 7 | 2.7 | 4.5 | 9.5 | 22 % |
| Regla: bulbar <= 6 o capacidad vital < 50 % | 8 | 1.6 | 6.4 | 10.7 | 13 % |

"Se plantea a" = pacientes por encima del umbral (o que cumplen la regla); "con el evento" y "casos que se escapan" = incidencia observada (Aalen-Johansen) dentro y fuera del grupo, en el horizonte; sensibilidad = proporción de los eventos que caen dentro del grupo.

## a) Plantear la gastrostomía ya · 12 meses
Evento: respiración antes o a la vez que la nutrición (VNI sola o con gastrostomía) en 12 meses. Incidencia observada en toda la muestra: 27.4 %.

| Umbral | Beneficio neto modelo | Actuar en todos | Regla clínica | Eventos en el grupo |
|---|---|---|---|---|
| 10 % | 0.1943 | 0.1937 | 0.0128 | 1111 |
| 20 % | 0.1184 | 0.0930 | 0.0048 | 940 |
| 30 % | 0.0750 | -0.0366 | -0.0053 | 635 |

El modelo supera en al menos 0,5 pacientes bien atendidos por cada 100 a la mejor alternativa (actuar en todos, en ninguno o la regla) entre umbrales del 12 % y el 50 % (todos con >= 20 eventos en el grupo).

**Por cada 100 pacientes** (todos):

| Estrategia | Se plantea a | De ellos, con el evento | De ellos, sin el evento | Casos que se escapan | Sensibilidad |
|---|---|---|---|---|---|
| Modelo, umbral 10 % | 97 | 27.2 | 69.7 | 0.3 | 99 % |
| Modelo, umbral 20 % | 67 | 22.9 | 44.3 | 4.5 | 84 % |
| Modelo, umbral 30 % | 34 | 15.6 | 18.8 | 11.9 | 57 % |
| Regla: bulbar <= 6 o capacidad vital < 50 % | 8 | 1.9 | 5.7 | 25.5 | 7 % |

**Por cada 100 pacientes, excluyendo a los 1,311 sin capacidad vital:**

| Estrategia | Se plantea a | De ellos, con el evento | De ellos, sin el evento | Casos que se escapan | Sensibilidad |
|---|---|---|---|---|---|
| Modelo, umbral 10 % | 96 | 29.0 | 67.3 | 0.3 | 99 % |
| Modelo, umbral 20 % | 69 | 24.9 | 43.7 | 4.4 | 85 % |
| Modelo, umbral 30 % | 38 | 17.8 | 20.6 | 11.5 | 61 % |
| Regla: bulbar <= 6 o capacidad vital < 50 % | 8 | 2.2 | 5.8 | 26.9 | 8 % |

"Se plantea a" = pacientes por encima del umbral (o que cumplen la regla); "con el evento" y "casos que se escapan" = incidencia observada (Aalen-Johansen) dentro y fuera del grupo, en el horizonte; sensibilidad = proporción de los eventos que caen dentro del grupo.

## b) Derivar a valoración respiratoria/VNI · 6 meses
Evento: VNI (sola o con gastrostomía) como primer evento en 6 meses. Incidencia observada en toda la muestra: 11.7 %.

| Umbral | Beneficio neto modelo | Actuar en todos | Regla clínica | Eventos en el grupo |
|---|---|---|---|---|
| 10 % | 0.0405 | 0.0191 | 0.0035 | 498 |
| 20 % | 0.0195 | -0.1035 | 0.0016 | 245 |
| 30 % | 0.0042 | -0.2611 | -0.0009 | 107 |

El modelo supera en al menos 0,5 pacientes bien atendidos por cada 100 a la mejor alternativa (actuar en todos, en ninguno o la regla) entre umbrales del 7 % y el 28 % (todos con >= 20 eventos en el grupo).

**Por cada 100 pacientes** (todos):

| Estrategia | Se plantea a | De ellos, con el evento | De ellos, sin el evento | Casos que se escapan | Sensibilidad |
|---|---|---|---|---|---|
| Modelo, umbral 10 % | 56 | 9.2 | 46.6 | 2.6 | 78 % |
| Modelo, umbral 20 % | 16 | 4.8 | 11.3 | 7.1 | 40 % |
| Modelo, umbral 30 % | 6 | 2.1 | 3.9 | 9.8 | 17 % |
| Regla: capacidad vital < 50 % | 2 | 0.5 | 1.4 | 11.2 | 4 % |

**Por cada 100 pacientes, excluyendo a los 1,311 sin capacidad vital:**

| Estrategia | Se plantea a | De ellos, con el evento | De ellos, sin el evento | Casos que se escapan | Sensibilidad |
|---|---|---|---|---|---|
| Modelo, umbral 10 % | 58 | 9.9 | 48.3 | 2.2 | 82 % |
| Modelo, umbral 20 % | 19 | 5.6 | 13.0 | 6.7 | 46 % |
| Modelo, umbral 30 % | 7 | 2.7 | 4.5 | 9.5 | 22 % |
| Regla: capacidad vital < 50 % | 3 | 0.7 | 1.8 | 11.3 | 6 % |

"Se plantea a" = pacientes por encima del umbral (o que cumplen la regla); "con el evento" y "casos que se escapan" = incidencia observada (Aalen-Johansen) dentro y fuera del grupo, en el horizonte; sensibilidad = proporción de los eventos que caen dentro del grupo.

## Conclusión (en lenguaje sencillo)

- **¿Sirve el modelo para decidir?** Sí, dentro de un rango de umbrales razonable. Para plantear
  la gastrostomía pensando en los próximos 12 meses, usar el modelo es mejor que planteársela a
  todos, a nadie o usar la regla simple (bulbar <= 6 o capacidad vital < 50 %) entre el 12 % y el 50 %
  de riesgo; a 6 meses, entre el 7 % y el 28 %.
- **En números, a 12 meses y con un umbral del 30 %:** de cada 100 pacientes se le plantearía a
  unos 34; de ellos, unos 16 tendrán afectación respiratoria antes
  o a la vez que la nutricional (para ellos plantear pronto la gastrostomía es lo indicado) y se
  escaparían unos 12 casos. La regla simple se lo plantearía a 8
  y acertaría en 2, dejando escapar 25: la regla mira sobre
  todo la deglución y la capacidad vital de hoy, y no detecta a quien tiene la función bulbar
  conservada pero va camino de la VNI, que es justo el grupo en el que conviene adelantar la
  gastrostomía.
- **A 6 meses** (umbral 20 %): el modelo se lo plantearía a 16 de cada 100
  (aciertos: 5; casos escapados: 7); la regla, a 8
  (aciertos: 1; escapados: 10). Para derivar a valoración
  respiratoria la curva es la misma (misma probabilidad) y el modelo es mejor que la regla
  "capacidad vital < 50 %" entre el 7 % y el 28 %.
- **Capacidad vital ausente:** 1,311 pacientes (25 %) no la
  tienen en la primera visita. Excluirlos cambia poco las tablas (ver arriba), así que las
  conclusiones no dependen de cómo se trate ese hueco en la regla.
- **Límites:** son decisiones sobre tratamientos *recibidos* en ensayos clínicos (PRO-ACT), no sobre
  la necesidad clínica; el umbral lo debe elegir el equipo con el paciente según cuánto pese
  intervenir pronto frente a intervenir sin necesidad. A 6 meses, por encima del ~30 % el modelo
  apenas aporta (se le plantearía a muy pocos pacientes); a 12 meses el rango útil es más amplio
  porque los eventos son más frecuentes.

## Aviso para la app (requisito)
Si falta el ΔFS (normalmente porque no hay fecha de inicio de síntomas), la app debe avisar de que
la predicción respiratoria (solo VNI, ambos, respiración antes o a la vez) es menos fiable: en ese
subgrupo el AUC de VNI a 12 meses es 0,56, frente a ~0,70 en el resto (`results/robustez.md`,
sección C). El aviso está también en `results/modelo_coeficientes.json` (campo `avisos`).

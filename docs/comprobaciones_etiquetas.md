# Comprobaciones de las etiquetas

Generado por `src/02_tabla_landmarks.py` (muestra principal).

## 1. R_3 en los landmarks en riesgo
- assert `R_3 > 3 o NaN` en todos los landmarks: **superado** (37,190 landmarks).
- R_3 == 4: 37,190; R_3 == 3,5 (media de registros del mismo día): 0; R_3 ausente (visita con ALSFRS original, sin ítems respiratorios): **0** (0.0 %). Estos se mantienen con la subescala respiratoria imputada (mediana de train) + indicador.
- Por tanto, la subescala respiratoria previa al evento solo varía por R1 + R2 (y R_3 = 4), sin fuga directa del ítem que define la VNI.

- Igualmente, en todos los landmarks Q3 > 1 (o ausente) y Q5b vacío (assert superado). Q3 = 2 en 4,657 landmarks (12.5 %).

## 2. Qué criterio dispara la etiqueta de gastrostomía (primera visita que cumple)
| Criterio en la visita del evento | Pacientes |
|---|---|
| Q3 <= 1 sin Q5b informado | 279 |
| Q5b informado con Q3 > 1 | 191 |
| Ambos | 543 |

## 3. Rebotes tras el evento
Regla de **estado absorbente**: el evento es la primera visita que cumple el criterio; los rebotes posteriores (p. ej. Q3 de 1 a 2) se ignoran.

| Evento | Pacientes con visitas posteriores | Con algún rebote | Visitas posteriores | Visitas con rebote |
|---|---|---|---|---|
| Gastrostomía (ni Q3 <= 1 ni Q5b) | 791 | 112 (14 %) | 3,018 | 339 |
| VNI (R_3 > 3) | 1,155 | 170 (15 %) | 4,911 | 440 |

## 4. Días entre la última visita ALSFRS y la muerte
Pacientes de la muestra principal que mueren sin gastrostomía ni VNI previas: 343. Mediana 38 días (P25 20, P75 74).

| Días | Pacientes |
|---|---|
| <= 0 | 2 |
| 1-30 | 143 |
| 31-61 | 85 |
| 62-91 | 46 |
| 92-183 | 30 |
| 184-365 | 19 |
| > 365 | 18 |

| Ventana tras la última visita | Muertes contadas como evento |
|---|---|
| 30 días (decisión 7, actual) | 145 |
| 60 días | 230 |
| 90 días | 276 |

Gráfico: `results/histograma_dias_ultima_visita_muerte.png`.

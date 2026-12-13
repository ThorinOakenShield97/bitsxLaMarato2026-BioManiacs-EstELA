# Evento siguiente (descriptivo)

Generado por `src/10_evento_siguiente.py`. **No es un modelo predictivo:** no hay eventos suficientes para ajustar modelos del evento siguiente con nuestro criterio (>= 100 por causa; muertes con la decisión 7: 69 tras la gastrostomía y 83 tras la VNI). Son incidencias acumuladas de Aalen-Johansen desde el primer evento, con la muerte como riesgo competitivo (no como censura), en pacientes con ALSFRS-R.

| Desde | Grupo | n | Otro tratamiento a 6 m | a 12 m | Muerte a 6 m | a 12 m | Eventos (otro / muerte) |
|---|---|---|---|---|---|---|---|
| gastrostomía → VNI / muerte | todos | 966 | 22.5 % | 35.7 % | 7.2 % | 10.1 % | 243 / 69 |
| gastrostomía → VNI / muerte | inicio bulbar | 424 | 25.5 % | 42.6 % | 5.2 % | 10.6 % | 113 / 27 |
| gastrostomía → VNI / muerte | inicio no bulbar | 484 | 18.6 % | 28.7 % | 9.1 % | 10.4 % | 112 / 40 |
| VNI → gastrostomía / muerte | todos | 1,429 | 25.4 % | 44.8 % | 6.5 % | 9.9 % | 354 / 83 |
| VNI → gastrostomía / muerte | inicio bulbar | 218 | 40.1 % | 61.2 % | 1.6 % | 3.6 % | 90 / 4 |
| VNI → gastrostomía / muerte | inicio no bulbar | 1,104 | 21.4 % | 40.2 % | 7.9 % | 12.0 % | 235 / 77 |

Gráfico: `results/evento_siguiente.png`.

Límites: el evento siguiente se fecha en la visita en que se detecta; la muerte solo cuenta si ocurre <= 30 días tras la última visita, así que está infraestimada; tiempo 0 = visita del primer evento (que ya se detecta con retraso). Son tratamientos recibidos en ensayos clínicos.

<!-- sensibilidad ventana muerte: generado por src/04_sensibilidad_ventana_muerte.py -->
## Sensibilidad: ventana de la muerte tras la última visita (decisión 7)
Mismo modelo landmark, misma CV (5 folds por paciente, semilla 42), landmark = primera visita. Cada celda: AUC · predicho / observado (Aalen-Johansen). Ventanas de 1, 2 y 3 meses (30,44 · m días).

| Horizonte | Causa | 30 días (145 muertes) | 60 días (230 muertes) | 90 días (276 muertes) |
|---|---|---|---|---|
| 6 m | solo gastrostomia | 0.841 · 5.8 / 5.2 % | 0.841 · 5.8 / 5.1 % | 0.840 · 5.7 / 5.2 % |
| 6 m | solo vni | 0.714 · 12.1 / 10.5 % | 0.712 · 12.0 / 10.4 % | 0.710 · 11.8 / 10.5 % |
| 6 m | muerte | 0.794 · 1.2 / 1.1 % | 0.780 · 1.9 / 1.5 % | 0.767 · 2.4 / 1.7 % |
| 6 m | respiracion antes o a la vez | 0.723 · 13.6 / 11.7 % | 0.721 · 13.5 / 11.6 % | 0.719 · 13.3 / 11.7 % |
| 12 m | solo gastrostomia | 0.822 · 12.6 / 12.4 % | 0.822 · 12.4 / 12.3 % | 0.821 · 12.3 / 12.2 % |
| 12 m | solo vni | 0.705 · 24.7 / 24.1 % | 0.697 · 24.3 / 23.8 % | 0.693 · 24.0 / 23.7 % |
| 12 m | muerte | 0.735 · 3.0 / 2.8 % | 0.734 · 4.6 / 4.7 % | 0.720 · 5.6 / 5.6 % |
| 12 m | respiracion antes o a la vez | 0.711 · 28.1 / 27.4 % | 0.702 · 27.6 / 27.1 % | 0.698 · 27.3 / 27.0 % |

**Conclusión:** en gastrostomía y VNI el cambio máximo entre 30 y 60/90 días es de 1.2 puntos (AUC × 100, riesgo predicho u observado), por debajo de 2 puntos: **se mantiene la ventana de 30 días como principal**. Lo que sí cambia es la muerte como primer evento: a 12 meses pasa de 2.8 % a 5.6 % observada con 90 días, así que la probabilidad de muerte sin evento previo del modelo principal es una estimación baja.
<!-- fin sensibilidad -->

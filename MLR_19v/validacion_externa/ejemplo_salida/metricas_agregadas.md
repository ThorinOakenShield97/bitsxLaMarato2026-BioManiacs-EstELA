# Validación externa: métricas agregadas

Landmarks evaluados: 585 (primera); etiqueta: alsfrs. Solo agregados; cifras con < 20 suprimidas.

| H | Desenlace | AUC [IC 95 %] | Casos / controles | Predicho / observado |
|---|---|---|---|---|
| 6 m | solo gastrostomía | suprimido | <20 / 447 | 3.8 / 1.4 % |
| 6 m | solo VNI | 0.741 [0.634–0.820] | 30 / 424 | 13.3 / 5.8 % |
| 6 m | ambos | suprimido | <20 / 452 | 1.2 / 0.4 % |
| 6 m | muerte | suprimido | <20 / 449 | 1.0 / 0.9 % |
| 6 m | respiración antes o a la vez | 0.755 [0.679–0.847] | 32 / 422 | 14.5 / 6.2 % |
| 12 m | solo gastrostomía | 0.705 [0.618–0.797] | 42 / 336 | 9.3 / 8.5 % |
| 12 m | solo VNI | 0.617 [0.561–0.683] | 121 / 257 | 28.0 / 25.8 % |
| 12 m | ambos | suprimido | <20 / 373 | 2.8 / 1.1 % |
| 12 m | muerte | suprimido | <20 / 369 | 2.6 / 2.2 % |
| 12 m | respiración antes o a la vez | 0.628 [0.578–0.682] | 126 / 252 | 30.9 / 26.9 % |

## Recalibración del intercepto (δ sumado a β0 de cada causa)

δ: solo gastrostomía -0.120, solo VNI -0.117, ambos +0.000, muerte +0.000 (causas recalibradas: solo gastrostomía, solo VNI).

| H | Desenlace | Pred. − obs. antes | Después (en muestra) | Después (validación cruzada) | Error por grupos antes / después (VC) |
|---|---|---|---|---|---|
| 6 m | solo gastrostomía | +2.4 pp | +2.0 pp | +2.7 pp | 2.6 / 2.8 pp |
| 6 m | solo VNI | +7.4 pp | +6.1 pp | +6.8 pp | 7.5 / 6.7 pp |
| 6 m | ambos | +0.8 pp | +0.9 pp | +0.8 pp | 0.9 / 0.9 pp |
| 6 m | muerte | +0.1 pp | +0.1 pp | +0.1 pp | 1.1 / 1.1 pp |
| 6 m | respiración antes o a la vez | +8.2 pp | +7.0 pp | +7.6 pp | 8.1 / 7.6 pp |
| 12 m | solo gastrostomía | +0.8 pp | +0.0 pp | +1.5 pp | 3.5 / 3.8 pp |
| 12 m | solo VNI | +2.3 pp | +0.0 pp | +1.1 pp | 8.0 / 7.6 pp |
| 12 m | ambos | +1.7 pp | +1.8 pp | +1.7 pp | 1.9 / 1.9 pp |
| 12 m | muerte | +0.4 pp | +0.5 pp | +0.5 pp | 3.2 / 3.3 pp |
| 12 m | respiración antes o a la vez | +4.0 pp | +1.8 pp | +2.8 pp | 7.9 / 7.5 pp |

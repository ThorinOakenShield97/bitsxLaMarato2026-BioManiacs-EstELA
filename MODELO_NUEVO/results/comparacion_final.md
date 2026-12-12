# Comparación final en la misma población

Generado por `src/11_comparacion_ensemble.py`. Primera visita de la muestra principal (5,152 pacientes comunes a los tres modelos), etiquetas y evaluación de 03. Todas son predicciones fuera de fold (los folds de zhip son distintos). AUC [IC 95 %]; Δ frente a David original con IC pareado; predicho / observado (Aalen-Johansen); error de calibración por deciles. zhip = CIF sin calibrar del estado 0. El ensemble es solo una comparación.

| H | Desenlace | Casos | Modelo | AUC [IC 95 %] | Δ vs David [IC] | Pred. / obs. | Error calib. |
|---|---|---|---|---|---|---|---|
| 6 m | solo gastrostomia | 272 | David original | 0.843 [0.817–0.867] | — | 5.8 / 5.2 % | 0.8 pp |
| 6 m | solo gastrostomia | 272 | Final | 0.843 [0.817–0.867] | +0.000 [+0.000; +0.000] | 5.8 / 5.2 % | 0.8 pp |
| 6 m | solo vni | 566 | David original | 0.712 [0.687–0.734] | — | 12.0 / 10.5 % | 1.7 pp |
| 6 m | solo vni | 566 | Final | 0.712 [0.687–0.734] | +0.000 [+0.000; +0.000] | 12.0 / 10.5 % | 1.7 pp |
| 6 m | ambos | 68 | David original | 0.793 [0.749–0.837] | — | 1.6 / 1.2 % | 0.4 pp |
| 6 m | ambos | 68 | Final | 0.793 [0.749–0.837] | +0.000 [+0.000; +0.000] | 1.6 / 1.2 % | 0.4 pp |
| 6 m | muerte | 54 | David original | 0.789 [0.727–0.851] | — | 1.2 / 1.1 % | 0.4 pp |
| 6 m | muerte | 54 | Final | 0.789 [0.727–0.851] | +0.000 [+0.000; +0.000] | 1.2 / 1.1 % | 0.4 pp |
| 6 m | respiracion antes o a la vez | 634 | David original | 0.721 [0.699–0.742] | — | 13.6 / 11.7 % | 1.9 pp |
| 6 m | respiracion antes o a la vez | 634 | Final | 0.721 [0.699–0.742] | +0.000 [+0.000; +0.000] | 13.6 / 11.7 % | 1.9 pp |
| 12 m | solo gastrostomia | 513 | David original | 0.824 [0.803–0.843] | — | 12.6 / 12.4 % | 2.0 pp |
| 12 m | solo gastrostomia | 513 | Final | 0.824 [0.803–0.843] | +0.000 [+0.000; +0.000] | 12.6 / 12.4 % | 2.0 pp |
| 12 m | solo vni | 989 | David original | 0.705 [0.684–0.722] | — | 24.7 / 24.1 % | 2.4 pp |
| 12 m | solo vni | 989 | Final | 0.705 [0.684–0.722] | +0.000 [+0.000; +0.000] | 24.7 / 24.1 % | 2.4 pp |
| 12 m | ambos | 134 | David original | 0.704 [0.663–0.742] | — | 3.3 / 3.4 % | 0.7 pp |
| 12 m | ambos | 134 | Final | 0.704 [0.663–0.742] | +0.000 [+0.000; +0.000] | 3.3 / 3.4 % | 0.7 pp |
| 12 m | muerte | 114 | David original | 0.742 [0.701–0.783] | — | 3.1 / 2.8 % | 0.4 pp |
| 12 m | muerte | 114 | Final | 0.742 [0.701–0.783] | +0.000 [+0.000; +0.000] | 3.1 / 2.8 % | 0.4 pp |
| 12 m | respiracion antes o a la vez | 1123 | David original | 0.712 [0.691–0.732] | — | 28.0 / 27.4 % | 3.0 pp |
| 12 m | respiracion antes o a la vez | 1123 | Final | 0.712 [0.691–0.732] | +0.000 [+0.000; +0.000] | 28.0 / 27.4 % | 3.0 pp |

**zhip y ensemble no disponibles en esta ejecución:** las predicciones fuera de fold de zhip se quitaron del repo. Las cifras de zhip en la misma población están en `results/modelo_final.md` (evaluación previa con los mismos archivos y el mismo código).

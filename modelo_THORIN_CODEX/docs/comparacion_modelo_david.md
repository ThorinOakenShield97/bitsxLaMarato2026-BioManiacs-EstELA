# Comparación con el modelo de David

Se comparan las métricas de primera visita a 12 meses publicadas en `modelo_DAVID_CLAUDE_OPUS/README.md` con las de este modelo, usando la misma muestra PRO-ACT y una validación cruzada de 5 folds por paciente.

| Causa | David: AUC [IC 95 %] | Codex: AUC [IC 95 %] | David: predicho / observado | Codex: predicho / observado |
|---|---:|---:|---:|---:|
| Solo gastrostomía | 0,824 [0,803–0,843] | 0,822 [0,799–0,841] | 12,6 / 12,4 % | 12,6 / 12,4 % |
| Solo VNI | 0,705 [0,684–0,722] | 0,705 [0,684–0,724] | 24,7 / 24,1 % | 24,7 / 24,1 % |
| Ambos | 0,704 [0,663–0,742] | 0,706 [0,667–0,744] | 3,3 / 3,4 % | 3,4 / 3,4 % |
| Muerte | 0,742 [0,701–0,783] | 0,735 [0,698–0,779] | 3,1 / 2,8 % | 3,0 / 2,8 % |
| Respiración antes o a la vez | 0,712 [0,691–0,732] | 0,711 [0,691–0,732] | 28,0 / 27,4 % | 28,1 / 27,4 % |

Las diferencias pequeñas son compatibles con una implementación independiente del mismo diseño y datos. No indican una mejora sustancial de discriminación frente al modelo de David. El ajuste Codex tuvo matrices singulares en `MNLogit` y usó regresión multinomial L2 estandarizada; por ello sus OR son estimaciones puntuales, sin errores estándar ni intervalos, y no deben compararse como inferencia con los coeficientes agrupados de David.

La ventaja medible de super-landmark frente al modelo mensual con predictores congelados es sobre todo la calibración a 12 meses. El próximo aporte diferencial debe venir de validación externa (ASSESS ALL ALS), integración de VOC-ALS tras validar su error de predicción, o una interfaz que facilite explorar las estimaciones.

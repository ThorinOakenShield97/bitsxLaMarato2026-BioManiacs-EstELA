# Ablación: variables de zhip para la VNI (fase 1 del modelo final)

Generado por `src/03b_ablacion.py`. Cada bloque se añade por separado a la base (modelo landmark de David) con los mismos 5 folds por paciente. Diferencia de AUC frente a la base con IC 95 % por bootstrap pareado de pacientes.

**Criterio fijado de antemano:** el AUC de solo VNI o de respiración antes o a la vez (6 o 12 m) mejora >= 0,01 con IC > 0; el AUC de gastrostomía no baja más de 0,005; el error de calibración no sube más de 0,5 puntos; ningún subgrupo con |predicho − observado| > 5 puntos a 12 m. Se evalúa en la primera visita, salvo `pend_resp` (en todas las visitas, porque no existe en la primera).

**Advertencia:** comparar varios bloques con la misma validación cruzada y quedarse con los que pasan es algo optimista (selección con los mismos datos que se evalúan).

## Landmark = primera visita

| Configuración | H | Causa | AUC | Δ AUC vs base [IC 95 %] | Pred./obs. | Error calib. | Máx. subgrupo |
|---|---|---|---|---|---|---|---|
| base | 6 m | solo gastrostomia | 0.843 | — | 5.8 / 5.2 % | 0.8 pp | 4.6 pp |
| base | 6 m | solo vni | 0.712 | — | 12.0 / 10.5 % | 1.7 pp | 4.6 pp |
| base | 6 m | respiracion antes o a la vez | 0.721 | — | 13.6 / 11.7 % | 1.9 pp | 4.6 pp |
| base | 12 m | solo gastrostomia | 0.824 | — | 12.6 / 12.4 % | 2.0 pp | 4.6 pp |
| base | 12 m | solo vni | 0.705 | — | 24.7 / 24.1 % | 2.4 pp | 4.6 pp |
| base | 12 m | respiracion antes o a la vez | 0.712 | — | 28.0 / 27.4 % | 3.0 pp | 4.6 pp |
| r1r2 | 6 m | solo gastrostomia | 0.844 | +0.000 [-0.000; +0.001] | 5.8 / 5.2 % | 0.7 pp | 4.5 pp |
| r1r2 | 6 m | solo vni | 0.712 | +0.000 [-0.001; +0.001] | 12.0 / 10.5 % | 1.7 pp | 4.5 pp |
| r1r2 | 6 m | respiracion antes o a la vez | 0.721 | -0.000 [-0.001; +0.000] | 13.6 / 11.7 % | 1.9 pp | 4.5 pp |
| r1r2 | 12 m | solo gastrostomia | 0.825 | +0.001 [+0.000; +0.001] | 12.5 / 12.4 % | 2.0 pp | 4.5 pp |
| r1r2 | 12 m | solo vni | 0.705 | -0.000 [-0.001; +0.000] | 24.7 / 24.1 % | 2.6 pp | 4.5 pp |
| r1r2 | 12 m | respiracion antes o a la vez | 0.711 | -0.000 [-0.001; +0.000] | 28.0 / 27.4 % | 3.3 pp | 4.5 pp |
| pend_resp | 6 m | solo gastrostomia | 0.843 | -0.001 [-0.002; +0.000] | 5.8 / 5.2 % | 0.8 pp | 4.5 pp |
| pend_resp | 6 m | solo vni | 0.712 | +0.000 [-0.000; +0.000] | 12.0 / 10.5 % | 1.5 pp | 4.5 pp |
| pend_resp | 6 m | respiracion antes o a la vez | 0.722 | +0.000 [-0.000; +0.000] | 13.6 / 11.7 % | 2.1 pp | 4.5 pp |
| pend_resp | 12 m | solo gastrostomia | 0.824 | -0.000 [-0.001; +0.001] | 12.6 / 12.4 % | 2.1 pp | 4.5 pp |
| pend_resp | 12 m | solo vni | 0.704 | -0.000 [-0.001; +0.000] | 24.7 / 24.1 % | 2.6 pp | 4.5 pp |
| pend_resp | 12 m | respiracion antes o a la vez | 0.712 | +0.000 [-0.000; +0.000] | 28.0 / 27.4 % | 2.8 pp | 4.5 pp |
| total | 6 m | solo gastrostomia | 0.846 | +0.003 [+0.000; +0.005] | 5.8 / 5.2 % | 0.9 pp | 4.9 pp |
| total | 6 m | solo vni | 0.715 | +0.003 [-0.001; +0.008] | 12.0 / 10.5 % | 1.6 pp | 4.9 pp |
| total | 6 m | respiracion antes o a la vez | 0.724 | +0.002 [-0.002; +0.006] | 13.6 / 11.7 % | 2.3 pp | 4.9 pp |
| total | 12 m | solo gastrostomia | 0.825 | +0.001 [-0.001; +0.002] | 12.6 / 12.4 % | 2.1 pp | 4.9 pp |
| total | 12 m | solo vni | 0.707 | +0.003 [-0.001; +0.007] | 24.9 / 24.1 % | 3.3 pp | 4.9 pp |
| total | 12 m | respiracion antes o a la vez | 0.714 | +0.002 [-0.001; +0.006] | 28.2 / 27.4 % | 3.8 pp | 4.9 pp |
| grip | 6 m | solo gastrostomia | 0.844 | +0.000 [-0.002; +0.004] | 5.8 / 5.2 % | 0.8 pp | 4.9 pp |
| grip | 6 m | solo vni | 0.713 | +0.001 [-0.004; +0.005] | 12.0 / 10.5 % | 1.5 pp | 4.9 pp |
| grip | 6 m | respiracion antes o a la vez | 0.723 | +0.002 [-0.002; +0.005] | 13.5 / 11.7 % | 2.0 pp | 4.9 pp |
| grip | 12 m | solo gastrostomia | 0.825 | +0.001 [-0.002; +0.003] | 12.6 / 12.4 % | 1.9 pp | 4.9 pp |
| grip | 12 m | solo vni | 0.700 | -0.005 [-0.008; -0.001] | 24.6 / 24.1 % | 2.5 pp | 4.9 pp |
| grip | 12 m | respiracion antes o a la vez | 0.708 | -0.003 [-0.006; -0.000] | 27.9 / 27.4 % | 2.7 pp | 4.9 pp |
| interaccion | 6 m | solo gastrostomia | 0.844 | +0.001 [-0.002; +0.004] | 5.8 / 5.2 % | 0.7 pp | 4.7 pp |
| interaccion | 6 m | solo vni | 0.715 | +0.002 [+0.001; +0.004] | 12.0 / 10.5 % | 1.5 pp | 4.7 pp |
| interaccion | 6 m | respiracion antes o a la vez | 0.725 | +0.003 [+0.001; +0.006] | 13.6 / 11.7 % | 1.9 pp | 4.7 pp |
| interaccion | 12 m | solo gastrostomia | 0.824 | +0.000 [-0.002; +0.003] | 12.6 / 12.4 % | 1.2 pp | 4.7 pp |
| interaccion | 12 m | solo vni | 0.705 | +0.000 [-0.001; +0.002] | 24.7 / 24.1 % | 2.8 pp | 4.7 pp |
| interaccion | 12 m | respiracion antes o a la vez | 0.713 | +0.001 [-0.001; +0.003] | 28.0 / 27.4 % | 3.2 pp | 4.7 pp |

## Landmark = todas las visitas

| Configuración | H | Causa | AUC | Δ AUC vs base [IC 95 %] | Pred./obs. | Error calib. | Máx. subgrupo |
|---|---|---|---|---|---|---|---|
| base | 6 m | solo gastrostomia | 0.866 | — | 6.8 / 6.6 % | 1.0 pp |  |
| base | 6 m | solo vni | 0.744 | — | 13.5 / 12.7 % | 1.4 pp |  |
| base | 6 m | respiracion antes o a la vez | 0.751 | — | 15.4 / 14.5 % | 1.5 pp |  |
| base | 12 m | solo gastrostomia | 0.832 | — | 13.3 / 13.8 % | 1.9 pp |  |
| base | 12 m | solo vni | 0.707 | — | 26.2 / 25.6 % | 2.4 pp |  |
| base | 12 m | respiracion antes o a la vez | 0.706 | — | 29.8 / 29.3 % | 2.7 pp |  |
| r1r2 | 6 m | solo gastrostomia | 0.865 | -0.000 [-0.001; +0.000] | 6.8 / 6.6 % | 1.0 pp |  |
| r1r2 | 6 m | solo vni | 0.744 | -0.000 [-0.001; +0.000] | 13.5 / 12.7 % | 1.3 pp |  |
| r1r2 | 6 m | respiracion antes o a la vez | 0.751 | -0.000 [-0.001; +0.000] | 15.4 / 14.5 % | 1.6 pp |  |
| r1r2 | 12 m | solo gastrostomia | 0.832 | -0.000 [-0.001; +0.000] | 13.3 / 13.8 % | 1.9 pp |  |
| r1r2 | 12 m | solo vni | 0.707 | -0.000 [-0.001; +0.000] | 26.2 / 25.6 % | 2.2 pp |  |
| r1r2 | 12 m | respiracion antes o a la vez | 0.706 | -0.000 [-0.001; +0.000] | 29.8 / 29.3 % | 2.5 pp |  |
| pend_resp | 6 m | solo gastrostomia | 0.866 | +0.000 [-0.001; +0.001] | 6.8 / 6.6 % | 1.0 pp |  |
| pend_resp | 6 m | solo vni | 0.744 | +0.000 [-0.000; +0.001] | 13.5 / 12.7 % | 1.4 pp |  |
| pend_resp | 6 m | respiracion antes o a la vez | 0.751 | +0.000 [-0.000; +0.000] | 15.4 / 14.5 % | 1.5 pp |  |
| pend_resp | 12 m | solo gastrostomia | 0.832 | +0.000 [-0.001; +0.001] | 13.3 / 13.8 % | 1.9 pp |  |
| pend_resp | 12 m | solo vni | 0.707 | +0.000 [-0.000; +0.001] | 26.2 / 25.6 % | 2.5 pp |  |
| pend_resp | 12 m | respiracion antes o a la vez | 0.707 | +0.000 [-0.000; +0.001] | 29.8 / 29.3 % | 2.8 pp |  |
| total | 6 m | solo gastrostomia | 0.866 | +0.000 [-0.001; +0.002] | 6.8 / 6.6 % | 0.9 pp |  |
| total | 6 m | solo vni | 0.749 | +0.005 [+0.001; +0.008] | 13.5 / 12.7 % | 1.3 pp |  |
| total | 6 m | respiracion antes o a la vez | 0.755 | +0.004 [+0.001; +0.006] | 15.4 / 14.5 % | 1.6 pp |  |
| total | 12 m | solo gastrostomia | 0.832 | -0.000 [-0.002; +0.001] | 13.3 / 13.8 % | 1.9 pp |  |
| total | 12 m | solo vni | 0.711 | +0.004 [-0.000; +0.007] | 26.1 / 25.6 % | 2.5 pp |  |
| total | 12 m | respiracion antes o a la vez | 0.709 | +0.003 [-0.000; +0.006] | 29.8 / 29.3 % | 2.9 pp |  |
| grip | 6 m | solo gastrostomia | 0.866 | +0.001 [-0.001; +0.002] | 6.8 / 6.6 % | 1.1 pp |  |
| grip | 6 m | solo vni | 0.746 | +0.002 [-0.001; +0.005] | 13.6 / 12.7 % | 1.3 pp |  |
| grip | 6 m | respiracion antes o a la vez | 0.752 | +0.001 [-0.001; +0.004] | 15.5 / 14.5 % | 1.5 pp |  |
| grip | 12 m | solo gastrostomia | 0.835 | +0.003 [+0.001; +0.005] | 13.2 / 13.8 % | 2.1 pp |  |
| grip | 12 m | solo vni | 0.707 | -0.001 [-0.004; +0.003] | 26.4 / 25.6 % | 2.2 pp |  |
| grip | 12 m | respiracion antes o a la vez | 0.705 | -0.001 [-0.004; +0.001] | 30.0 / 29.3 % | 2.2 pp |  |
| interaccion | 6 m | solo gastrostomia | 0.865 | -0.000 [-0.002; +0.002] | 6.9 / 6.6 % | 0.7 pp |  |
| interaccion | 6 m | solo vni | 0.744 | +0.000 [-0.001; +0.001] | 13.5 / 12.7 % | 1.2 pp |  |
| interaccion | 6 m | respiracion antes o a la vez | 0.752 | +0.001 [+0.000; +0.003] | 15.4 / 14.5 % | 1.6 pp |  |
| interaccion | 12 m | solo gastrostomia | 0.833 | +0.001 [-0.001; +0.003] | 13.4 / 13.8 % | 1.4 pp |  |
| interaccion | 12 m | solo vni | 0.707 | -0.000 [-0.001; +0.001] | 26.1 / 25.6 % | 2.2 pp |  |
| interaccion | 12 m | respiracion antes o a la vez | 0.707 | +0.000 [-0.001; +0.002] | 29.8 / 29.3 % | 2.6 pp |  |

## Decisión por bloque

| Bloque | Criterios | Aceptado |
|---|---|---|
| r1r2 | VNI ✗ · gastro ✓ · calib ✓ · subgrupos ✓ | no |
| pend_resp | VNI ✗ · gastro ✓ · calib ✓ · subgrupos ✓ | no |
| total | VNI ✗ · gastro ✓ · calib ✗ · subgrupos ✓ | no |
| grip | VNI ✗ · gastro ✓ · calib ✓ · subgrupos ✓ | no |
| interaccion | VNI ✗ · gastro ✓ · calib ✓ · subgrupos ✓ | no |

**Bloques aceptados:** ninguno.

Método de ajuste por configuración: base: statsmodels MNLogit; r1r2: statsmodels MNLogit; pend_resp: statsmodels MNLogit; total: statsmodels MNLogit; grip: statsmodels MNLogit; interaccion: statsmodels MNLogit

# Modelo final del equipo

Modelo final del Reto 1 ELA (bitsxLaMarató 2026), construido combinando los tres modelos del repo:
- `modelo_DAVID_CLAUDE_OPUS/` (David);
- `modelo_THORIN_CODEX/` (Thorin);
- `modelo_zhip/gastrostomia-als/` (zhip).

Punto de partida: la comparación de `modelo_DAVID_CLAUDE_OPUS/docs/comparacion_modelos.md`.

**En una frase:** el modelo final es el modelo landmark multinomial de David, que es interpretable,
está calibrado y cumple la normativa. Lleva además la robustez técnica de Thorin y la idea del
evento siguiente de zhip, solo como información descriptiva. Las variables de zhip que se
probaron para mejorar la VNI **no pasaron el criterio fijado de antemano**, así que sus
predicciones son las mismas que las del modelo de David. zhip sigue siendo el modelo que mejor
discrimina la VNI y queda documentado como retador.

## 1. Qué se ha cogido de cada modelo y por qué

| Pieza | Origen | ¿Entra? | Motivo |
|---|---|---|---|
| Pipeline completo: etiquetas, cohorte, landmarks, MNLogit multinomial, OR con IC agrupados, evaluación, sensibilidad, subgrupos, Lizio, utilidad, voz y app con motor probado | David | **Sí (núcleo)** | Sigue AGENT_CONTEXT, interpretable, bien calibrado y sin datos por paciente en git. |
| Variables para la VNI: R1 y R2 por separado, pendiente respiratoria de 3 meses, total del ALSFRS-R, fuerza de prensión e interacción inicio bulbar × bulbar | zhip | **No** (probadas) | Ninguna mejora el AUC de VNI en ≥ 0,01 (ver la ablación). Se dejan calculadas en `01` y como opción en `03` (`MODELO_BLOQUES`). |
| Respaldo L2 si MNLogit no converge, indicado en las salidas (`metodo_ajuste` en el JSON) | Thorin | **Sí** | Red de seguridad. En esta ejecución **no se usó**: MNLogit convergió en todos los ajustes. |
| Brier en la comparación con Lizio | Thorin | **Sí** | Completa la comparación: AUC, Brier y calibración. |
| Evento siguiente (tras la gastrostomía → VNI o muerte; tras la VNI → gastrostomía o muerte) | zhip (idea) | **Solo descriptivo** | No hay eventos suficientes para ajustar modelos (≥ 100 por causa): 69 muertes tras la gastrostomía y 83 tras la VNI con la decisión 7. Se muestra la incidencia acumulada con Aalen-Johansen (`results/evento_siguiente.md`) y la app la enseña como dato descriptivo. |
| Ensemble (media de las CIF del modelo final y de zhip) | zhip | Solo comparación | Pendiente en esta ejecución (ver la sección 3). Nunca para la app. |
| Calibración isotónica, definición de la muerte, reloj desde la entrada al ensayo, laboratorio y neurofilamentos de zhip | zhip | **No** | La isotónica descalibra a 12 m; su muerte contradice la decisión 7; el reloj desde el ensayo no es trasladable; laboratorio y neurofilamentos suelen faltar en consulta. |

## 2. Ablación (fase 1)

Bloques y criterio fijados antes de ver los resultados (`src/03b_ablacion.py`). Cada bloque se
añade por separado a la base, con los mismos 5 folds por paciente. Diferencia de AUC frente a la
base con IC 95 % por bootstrap pareado de pacientes.

Un bloque se acepta si cumple todo:
- el AUC de solo VNI o de respiración antes o a la vez (6 o 12 m) mejora ≥ 0,01 con el IC por
  encima de 0;
- el AUC de gastrostomía no baja más de 0,005;
- el error de calibración no sube más de 0,5 puntos;
- ningún subgrupo tiene un error de más de 5 puntos a 12 m.

Se evalúa en la primera visita; la pendiente respiratoria, en todas las visitas, porque no existe
en la primera.

| Bloque | Mejor Δ AUC de VNI o respiración [IC 95 %] | Peor Δ AUC de gastrostomía | Máx. Δ error de calibración | Máx. subgrupo | Criterios | Aceptado |
|---|---|---|---|---|---|---|
| R1 + R2 por separado | +0,000 [−0,001; +0,001] | +0,000 | +0,3 pp | 4,5 pp | VNI ✗ · gastro ✓ · calib ✓ · subgrupos ✓ | No |
| Pendiente respiratoria 3 m (todas las visitas) | +0,000 [−0,000; +0,001] | +0,000 | +0,1 pp | 4,5 pp | VNI ✗ · gastro ✓ · calib ✓ · subgrupos ✓ | No |
| ALSFRS-R total | +0,003 [−0,002; +0,008] | +0,001 | **+0,9 pp** | 4,9 pp | VNI ✗ · gastro ✓ · calib ✗ · subgrupos ✓ | No |
| Fuerza de prensión | +0,002 [−0,002; +0,005] | +0,000 | +0,1 pp | 4,9 pp | VNI ✗ · gastro ✓ · calib ✓ · subgrupos ✓ | No |
| Inicio bulbar × bulbar | +0,003 [+0,001; +0,006] | +0,000 | +0,4 pp | 4,7 pp | VNI ✗ · gastro ✓ · calib ✓ · subgrupos ✓ | No |

Tabla completa: `results/ablacion.md` y `results/ablacion.csv`.

**Advertencia:** comparar varios bloques con la misma validación cruzada y quedarse con los que
pasan es algo optimista. Aquí no cambia la conclusión, porque no pasa ninguno.

**Por qué no aportan:**
- **R1 + R2:** en los landmarks en riesgo R3 vale siempre 4, así que la subescala respiratoria ya
  es R1 + R2 + 4. Separarlas apenas añade información.
- **Pendiente respiratoria:** casi siempre es 0 en tres meses.
- **Fuerza de prensión:** falta en el 84 % de las primeras visitas (solo 1.529 pacientes la
  tienen).
- **Total e interacción:** mejoran algo, pero muy por debajo de 0,01.

La ventaja de zhip en VNI, por tanto, no viene de estos bloques. En su modelo pesan también:
- el retraso diagnóstico (meses de inicio a diagnóstico);
- la creatinina;
- la capacidad vital basal y mínima;
- los meses desde el diagnóstico;
- la no linealidad de los árboles.

Son **hipótesis para trabajo futuro**. No se han probado aquí: elegirlas después de ver los
resultados invalidaría la ablación.

## 3. Comparación final en la misma población

Primera visita de la muestra principal (5.152 pacientes, comunes a todos los modelos), etiquetas
y evaluación de `03`. Todas son predicciones fuera de fold.

AUC [IC 95 %] · Δ frente a David [IC pareado] · predicho / observado (Aalen-Johansen).

| H | Desenlace | David original | Final | zhip (CIF sin calibrar) | Ensemble final + zhip |
|---|---|---|---|---|---|
| 6 m | Solo gastrostomía | 0,843 [0,817–0,867] · 5,8 / 5,2 % | **= David** | 0,852 [0,827–0,876] · Δ +0,008 [−0,001; +0,020] · 5,7 / 5,2 % | pendiente |
| 6 m | Solo VNI | 0,712 [0,687–0,734] · 12,0 / 10,5 % | **= David** | 0,752 [0,730–0,772] · **Δ +0,039 [+0,025; +0,056]** · 11,5 / 10,5 % | pendiente |
| 6 m | Respiración antes o a la vez | 0,721 [0,699–0,742] · 13,6 / 11,7 % | **= David** | 0,760 [0,741–0,780] · **Δ +0,039 [+0,025; +0,053]** · 12,7 / 11,7 % | pendiente |
| 6 m | Muerte | 0,789 · 1,2 / 1,1 % | **= David** | 0,797 · Δ +0,008 · 2,5 / 1,1 % | pendiente |
| 12 m | Solo gastrostomía | 0,824 [0,803–0,843] · 12,6 / 12,4 % | **= David** | 0,825 [0,801–0,846] · Δ +0,001 [−0,009; +0,011] · 12,7 / 12,4 % | pendiente |
| 12 m | Solo VNI | 0,705 [0,684–0,722] · 24,7 / 24,1 % | **= David** | 0,722 [0,702–0,741] · **Δ +0,018 [+0,005; +0,033]** · 24,7 / 24,1 % | pendiente |
| 12 m | Respiración antes o a la vez | 0,712 [0,691–0,732] · 28,0 / 27,4 % | **= David** | 0,731 [0,713–0,749] · **Δ +0,019 [+0,006; +0,032]** · 27,4 / 27,4 % | pendiente |
| 12 m | Muerte | 0,742 · 3,1 / 2,8 % | **= David** | 0,783 · Δ +0,041 · **6,9 / 2,8 %** | pendiente |

- **Final = David original:** predicciones idénticas, porque no se aceptó ningún bloque
  (`results/comparacion_final.md`).
- **zhip:** evaluación del 12-12-2026, hecha con sus predicciones fuera de fold del estado 0, el
  mismo código y la misma población. Está documentada en
  `modelo_DAVID_CLAUDE_OPUS/docs/comparacion_modelos.md`.
- **Ensemble pendiente:** el equipo quitó del repo las predicciones fuera de fold de zhip (commit
  `517a98d`), que eran datos por paciente. Para calcularlo hay que regenerarlas fuera del repo con
  su código (necesita `lightgbm` y `scikit-survival`) y ejecutar
  `ZHIP_OOF=/tmp/.../oof_state0.parquet .venv/bin/python modelo_FINAL/src/11_comparacion_ensemble.py`.
- **Lectura:** zhip discrimina mejor la VNI (+0,02 a +0,04) y su CIF sin calibrar está bien
  calibrada, salvo la muerte, que sobreestima por su definición. El modelo final conserva la
  interpretabilidad y el cumplimiento a cambio de esa diferencia, que se declara como el precio de
  la interpretabilidad.

**Otras validaciones del modelo final** (vueltas a ejecutar en `modelo_FINAL/`):
- **Ventana de muerte** (`results/sensibilidad_ventana_muerte.md`): gastrostomía y VNI cambian
  ≤ 1,3 puntos; se mantienen los 30 días.
- **Lizio con Brier** (`results/robustez.md`), con FVC: AF-PM tiene AUC 0,799 y Brier 0,081;
  nuestro modelo, 0,808 y 0,057. AF-PM predice un 15,2 % frente a un 5,9 % observado; el nuestro,
  un 7,3 %.
- **Subgrupos:** ninguno con un error de más de 5 puntos a 12 meses.
- **Utilidad** (`results/utilidad.md`): beneficio neto útil entre el 12 % y el 50 % a 12 meses.
- **Evento siguiente** (`results/evento_siguiente.md`, descriptivo), a 12 meses:
  - tras la gastrostomía, el 35,7 % recibe VNI y el 10,1 % muere (inicio bulbar: 42,6 % VNI);
  - tras la VNI, el 44,8 % recibe gastrostomía y el 9,9 % muere (inicio bulbar: 61,2 %
    gastrostomía).
- **Voz** (`results/voz.md`): sin cambios respecto a David; no se usa en el cálculo.
- **Test de la app** (`tests/test_app.py`): 5/5 superados. El motor reproduce `03` con una
  diferencia menor de 1e-9.

## 4. Limitaciones
- **Discriminación moderada de la VNI** (AUC 0,71-0,72), inferior a la de un modelo de árboles con
  más variables (zhip). La ablación con las variables elegidas de antemano no la mejoró.
- **Población y etiquetas:**
  - pacientes de ensayos clínicos (PRO-ACT), con solo validación interna (falta ASSESS ALL ALS);
  - gastrostomía y VNI son tratamientos recibidos y se fechan en la visita en que se detectan
    (retraso mediano de unos 20 días);
  - la muerte está infraestimada por la ventana de 30 días.
- **Evento siguiente:** solo descriptivo; no hay eventos suficientes para un modelo.
- **Ensemble** pendiente por la retirada (correcta) de los datos de zhip del repo.
- **Covariables congeladas en cada landmark:** la predicción hay que actualizarla en cada visita.
- **Voz:** el modelo de voz no reconoce bulbar ≤ 6; no se usa en el cálculo ni se publica hasta
  confirmar las condiciones de VOC-ALS.

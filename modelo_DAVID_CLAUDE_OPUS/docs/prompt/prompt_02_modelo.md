Lee AGENT_CONTEXT.md entero (incluida la sección de decisiones de preparación de datos).
Entrada: data/processed/visitas.parquet y data/processed/eventos.parquet, solo muestra_principal.
Antes de programar, dime en 5-10 líneas qué vas a hacer y espera mi OK.

Correcciones previas en src/01_preparar_datos.py:
- vni_basal: añade vni_basal_observada (0/1); cuando no sea observable, vni_basal = NaN.
- Inicio bulbar desconocido (416 pacientes): categoría propia ("desconocido"), no NaN suelto.
Vuelve a ejecutar 01 tras estos cambios.

Tarea A: crea src/02_tabla_persona_mes.py → data/processed/persona_mes.parquet
- Una fila por paciente y mes k (intervalo [30.44·k, 30.44·(k+1)) días desde la entrada),
  desde k = 0 hasta el mes del primer evento o de la censura (última visita).
- Covariables de cada fila = las de la última visita con Delta <= inicio del intervalo
  (nada del futuro). Si la última visita es muy antigua (> 90 días), marca covariables_antiguas.
- Salida y: 0 sin evento, 1 solo gastrostomía, 2 solo VNI, 3 ambos, 4 muerte, según el mes en
  que cae la visita del evento (o Death_Days). Tras el primer evento el paciente no aporta filas.
- Imprime: nº de filas, pacientes, y nº de filas por categoría de y (debe cuadrar con los
  primeros eventos de 01).

Tarea B: crea src/03_modelo_multinomial.py
- Partición 80/20 por subject_id (semilla fija). Todo lo que aprenda de los datos (medianas de
  imputación, escalado) se ajusta SOLO con train.
- Predictores: bulbar, respiratoria, capacidad vital %, vc_tipo, % cambio de peso, ΔFS,
  pendientes de bulbar y capacidad vital, edad, sexo, inicio bulbar (con "desconocido"),
  vni_basal no aplica en esta muestra, mes desde la entrada en tramos (0–2, 3–5, 6–8, 9–11, 12+),
  e indicadores de ausente (imputa con la mediana de train + indicador).
- Modelo: regresión logística multinomial con statsmodels (MNLogit), categoría de referencia 0.
  Guarda la tabla de odds ratios con IC 95 % en results/odds_ratios.csv. Si MNLogit no converge,
  usa scikit-learn LogisticRegression(multinomial) con regularización suave y dilo.
- Predicción dinámica: para cada visita del test (landmark), encadena las probabilidades mensuales
  (con las covariables del landmark y el mes avanzando) y calcula la incidencia acumulada a 3, 6
  y 12 meses de cada categoría, más P(respiración antes o a la vez) = solo VNI + ambos.
- Evaluación en test, horizonte 6 y 12 meses, landmark = primera visita y, aparte, todas las visitas:
  AUC por causa (evento de esa causa dentro del horizonte frente a quienes no la tienen y siguen
  observados hasta el horizonte o tienen otro evento antes), y calibración por deciles de riesgo
  frente a la incidencia observada con Aalen-Johansen (lifelines). Gráficos en results/.
  Si algún AUC > 0,95, para y busca una fuga de información.
- Guarda results/metricas.md (tabla clara) y results/modelo_coeficientes.json (solo los
  coeficientes, medianas de imputación y nombres de variables, para la app; NUNCA datos de pacientes).

Entorno: instala en .venv lo que falte (statsmodels, scikit-learn, lifelines, matplotlib) y dime
el comando antes. Ejecuta los scripts y enséñame la salida.
No escribas nada fuera de src/, data/processed/, results/ y docs/.
Solo puedes modificar AGENT_CONTEXT.md para añadir decisiones nuevas al final de su sección.
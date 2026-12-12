Lee AGENT_CONTEXT.md entero. Mira también PROACT/z_build_dataset_and_train.py por si hay algo
reutilizable, pero las decisiones de AGENT_CONTEXT.md mandan.

Los datos están en:
/home/david-lazaro-alfranca/Desktop/hackathones/hackathon_bitsxlamarato_2026/Datasets/2026_07_28_PROACT_ALL_FORMS/
En el código usa la ruta relativa ../Datasets/2026_07_28_PROACT_ALL_FORMS/ (definida en una
constante al principio del script) para que funcione en los ordenadores del equipo.

Tarea: crea src/01_preparar_datos.py que construya las tablas de visitas y eventos de PRO-ACT.
Para orientarte, lee solo cabeceras y muestras pequeñas de los CSV; no cargues tablas enteras
en la conversación. Antes de programar, dime en 5-10 líneas qué vas a hacer y espera mi OK.

Pasos:
1. Visitas ALSFRS: una fila por paciente y ALSFRS_Delta (agrega duplicados del mismo día).
   Convierte todo a numérico. Subescalas bulbar (Q1+Q2+Q3) y respiratoria (R1+R2+R3).
   Flag es_alsfrs_r. Muestra principal: pacientes con ALSFRS-R.
2. Capacidad vital y peso: une a cada visita el último valor con Delta <= visita
   (capacidad vital hasta 90 días antes, peso hasta 60), sin mirar el futuro.
   Capacidad vital = máximo de pct_of_Normal_Trial_1..3 de FVC; si no, de SVC; columna vc_tipo.
3. Peso: % de cambio respecto a la primera medida del paciente; unidades según la decisión 10;
   marca y descarta saltos > ±30 %. IMC solo con unidades fiables.
4. Variables por visita: meses desde la entrada, meses desde el inicio (Onset_Delta, con el
   filtro de plausibilidad de la decisión 11), ΔFS = (48 - ALSFRS_R_Total) / meses desde inicio,
   pendientes de bulbar y de capacidad vital usando solo visitas previas (mínimo 2),
   inicio bulbar, edad, sexo. Indicadores de valor ausente.
5. Eventos por paciente: primera visita con gastrostomía, primera con VNI (definiciones de
   AGENT_CONTEXT.md), y la visita anterior a cada una. Marca "ambos" si coinciden en la misma
   visita. Muerte según la decisión 7.
6. Exclusiones de la decisión 8 y diagrama de flujo TRIPOD en print y en docs/flujo_pacientes.md.
7. Validación de la etiqueta de gastrostomía: en F_PROACT_ADVERSEEVENTS.csv busca
   "Gastrostomy tube insertion" (revisa variantes del texto y en qué columna está el tiempo).
   Compara su tiempo con la primera visita que cumple la regla del ALSFRS. Guarda en
   docs/validacion_etiqueta_gastrostomia.md: nº de pacientes, % detectados por la regla,
   mediana y rango del desfase en días, y cuántos se detectan antes y después.
8. Guarda data/processed/visitas.parquet y data/processed/eventos.parquet.

Entorno: comprueba que pandas, numpy y pyarrow están instalados. Si falta alguno, dime el
comando para instalarlo en un entorno virtual .venv en la raíz del repo y espera a que lo
ejecute. Después ejecuta el script y enséñame la salida.

Al final imprime: pacientes, visitas, nº de primeros eventos por categoría (solo gastrostomía,
solo VNI, ambos, muerte, censurados), % de visitas sin capacidad vital reciente y sin peso
reciente, y el resumen de la validación de la etiqueta.

No escribas nada fuera de src/, data/processed/ y docs/. No modifiques AGENT_CONTEXT.md.
No leas ni toques Marenostrum_password.
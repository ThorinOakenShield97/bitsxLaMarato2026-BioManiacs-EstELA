# MODEL_SPEC: especificación matemática del modelo final

Versión del documento: **2.0 (definitiva, fase 0)**. Modelo: `modelo_web.json` v1.0.0.

**Fuente de verdad:** las reglas del **entrenamiento** (`modelo_FINAL/src/01_preparar_datos.py`
y `src/03_modelo_landmark.py`). El motor de referencia de la web es `modelo_FINAL/src/motor_web.py`:
- toma el diseño y la predicción de `app/motor.py`, comprobados frente a 03 con una diferencia
  menor de 1e-9;
- añade la derivación completa de 01.

Los vectores golden (`web/model/golden/`) están verificados frente a 03 (diferencia máxima 8e-16)
y frente a las funciones de 01 (pendientes y ventanas).

> La web reproduce este documento **exactamente**. Todo número (coeficientes, medianas, rangos,
> umbrales) se lee de `web/model/modelo_web.json`; nada se escribe a mano. Si algo no está claro,
> se para y se pregunta.

---

## 1. Qué predice el modelo

Para una persona con ELA, en una visita clínica `t0` en la que **todavía no ha tenido
gastrostomía ni VNI**, el modelo estima, para cada mes `s = 1…12` posterior a la visita, la
probabilidad de que ocurra el **primer evento** de cada tipo:

| Código | Categoría | Significado |
|---|---|---|
| 0 | `sin_evento` | sigue sin gastrostomía, sin VNI y vivo ese mes (referencia) |
| 1 | `solo_gastrostomia` | la gastrostomía aparece sola como primer evento |
| 2 | `solo_vni` | la VNI aparece sola como primer evento |
| 3 | `ambos` | gastrostomía y VNI aparecen en la misma visita |
| 4 | `muerte` | muerte sin gastrostomía ni VNI previas |

**Diseño:** super-landmark en tiempo discreto. Cada visita sin evento previo es un landmark; las
covariables se congelan en `t0` y el horizonte `s` entra como predictor. Hay riesgos competitivos:
la muerte **no** es censura. Horizonte máximo: **12 meses**.

## 2. Unidades de tiempo
- Todo en **días desde la primera visita del paciente**, que es el **día 0**. `meses = días / 30.44`.
- Mes `s` desde el landmark: `(t0 + 30.44·(s−1), t0 + 30.44·s]`.
- La web puede pedir fechas, pero debe convertirlas a días desde la primera visita antes de
  llamar al motor.
- Inicio de síntomas: **meses desde el inicio en la primera visita** (`meses_inicio_primera`).

## 3. Cuándo aplica el modelo (aplicabilidad absorbente)

Se calcula una **marca de evento por registro, antes de promediar** los registros del mismo día:
- gastrostomía: `Q3 ≤ 1`, o `Q5b` informado, o casilla "ya tiene gastrostomía";
- VNI: `R3 (Q12) ≤ 3`, o casilla "ya usa VNI".

Si **cualquier** registro del día cumple la regla, la visita es un evento. El modelo **no aplica**
en una visita si **esa visita o cualquier visita anterior** es un evento (estado absorbente). En
ese caso no se calcula ninguna predicción y se muestra el aviso `no_aplica`.

Población de entrenamiento: 5.152 pacientes de PRO-ACT con ALSFRS-R y 37.190 landmarks. Solo hay
validación interna (CV por paciente). En los landmarks, R3 = 4 siempre.

## 4. Entradas (formato del motor)

Paciente:
- `edad` (años en la primera visita, o null);
- `sexo` (`mujer` / `hombre` / null);
- `inicio` (`bulbar` / `no_bulbar` / `desconocido`; "limb and bulbar" cuenta como `bulbar`);
- `meses_inicio_primera` (o null);
- `registros`: lista de registros.

Cada registro lleva `dia` y, opcionalmente:
- `items`: `q1`..`q12`, `q5a` y `q5b`, enteros de 0 a 4;
- **o** `bulbar`, `respiratoria` y `total`;
- `gastrostomia` y `vni` (bool);
- `vc` (un valor) **o** `vc_intentos` (lista), junto con `vc_tipo` (`FVC`/`SVC`);
- `peso` y `peso_unidad` (`kg` / `lb` / null);
- `autoinforme` (bool).

Un registro sin datos del ALSFRS-R (solo capacidad vital o solo peso) es una **medición**, no una
visita: sirve para las ventanas, pero no genera landmark.

**Requisito de la UI: sexo y edad son obligatorios en la primera visita.** El motor conserva la
regla del entrenamiento para los ausentes:
- `sexo` ausente → moda del entrenamiento (0 = hombre);
- `edad` ausente → mediana + `edad_ausente = 1`.

La interfaz no debe dejar continuar sin esos dos campos. Los golden A03 y A04 prueban el motor con
ellos ausentes, solo para comprobar la equivalencia. La edad es la de la **primera visita** y se
mantiene fija en todas las visitas, como en PRO-ACT (edad al entrar en el ensayo).

## 5. Variables derivadas (reglas exactas; solo datos con día ≤ t0)

> **Regla general:** cada variable de la visita `t0` se calcula solo con registros de día ≤ `t0`.
> **Única excepción (regla del entrenamiento, se mantiene):** la **unidad** de las medidas de peso
> **sin unidad** se deduce con **toda la historia del paciente**, incluidas las visitas posteriores
> a `t0` (§5.4). Solo afecta a la unidad (kg o lb) con la que se interpreta un valor sin unidad;
> nunca se usa un **valor** posterior a `t0`. En la web no ocurre, porque **la UI exige la unidad**
> en cada peso. La regla se conserva en el motor solo para la equivalencia con el entrenamiento y
> con los golden (P04, P05).

### 5.1 Registros del mismo día
- **ALSFRS-R:** se promedian los ítems (`q*`) y los totales de los registros del día. Las marcas de
  evento se calculan **antes** de promediar (ver §3).
- **Capacidad vital:** máximo por día y tipo (ver §5.3).
- **Peso:** media en kg por día (ver §5.4).

### 5.2 Subescalas y total
- `bulbar = Q1 + Q2 + Q3`, con los ítems promediados del día. Si solo se dan subescalas, se usa la
  media de las `bulbar` dadas.
- `respiratoria = R1 + R2 + R3` (`q10 + q11 + q12`).
- `total`: media de los totales dados. Si falta y están los 12 ítems, se usa la suma, con
  `Q5 = Q5a` o, si falta, `Q5b`. Fuera de 0–48 → ausente.

### 5.3 Capacidad vital (`vc`, `vc_tipo`)
- Por intento: fuera de **10–200 %** → descartado. Valor de la medida = **máximo** de los intentos
  válidos. Por día y tipo, el máximo.
- En la visita: **última FVC con día en `[t0 − 90, t0]`**; si no hay, **última SVC** en esa
  ventana; si tampoco, ausente (`vc_tipo` ausente → `vc_SVC = 0`).
- La ventana incluye los extremos: 90 días entra, 91 no.

### 5.4 Peso → `peso_pct_cambio`
- Unidades: `kg`, o `lb × 0.45359237`. Las medidas **sin unidad** toman la unidad más frecuente
  de las medidas con unidad del paciente (empate: kg); si no hay ninguna, se supone kg.
  - **Excepción a "solo día ≤ t0":** esa unidad más frecuente se calcula con **todas** las medidas
    de peso con unidad del paciente, también las **posteriores** a `t0` (así lo hace 01:
    `moda = p[explicita].groupby("subject_id").u.agg(lambda x: x.mode().iloc[0])`, sobre todas las medidas). Solo cambia la unidad de los pesos
    sin unidad, no los valores que se usan. La UI exige la unidad, así que en la web no se da.
- Media diaria en kg; solo se usan pesos > 0.
- **Filtro de saltos:** recorriendo los días en orden, se descarta una medida si
  `|peso / último_aceptado − 1| > 0.30`. La primera siempre se acepta y el "último aceptado" solo
  se actualiza con medidas aceptadas.
- `peso_pct_cambio = (último aceptado con día en [t0 − 60, t0] / primer aceptado − 1) · 100`.
  **Negativo = pérdida.** Si no hay ninguno en la ventana, ausente (60 entra, 61 no).

### 5.5 Tiempo desde el inicio (`meses_desde_inicio`)
- `día_inicio = −meses_inicio_primera · 30.44` (relativo al día 0).
- **Plausible solo si `−3650 ≤ día_inicio ≤ 0`**; si no, ausente y aviso `inicio_no_plausible`.
- `meses_desde_inicio = (t0 − día_inicio) / 30.44`.

### 5.6 Velocidad de progresión (`dfs`)
- `dfs = (48 − total) / meses_desde_inicio`, **solo si `meses_desde_inicio > 0`** y hay total; si
  no, ausente. No se aplica `max(·, 1)`.

### 5.7 Pendientes (`pend_bulbar`, `pend_vc`)
- MCO del valor frente al tiempo en meses (`días / 30.44`), en **unidades/mes**:
  `pendiente = Σ (x − x̄)(y − ȳ) / Σ (x − x̄)²`.
- Medidas con día en **`[t0 − 182.64, t0]`** (6 · 30.44, extremos incluidos), con **≥ 2 medidas**
  y **≥ 30 días** entre la primera y la última. Si no, ausente.
- `pend_bulbar`: serie de visitas ALSFRS (bulbar del día).
- `pend_vc`: serie diaria de capacidad vital (FVC si hay ese día; si no, SVC), con todas las
  mediciones (no solo las de las visitas).

### 5.8 Variables calculadas pero NO usadas por el modelo final
R1 y R2 por separado, pendiente respiratoria de 3 meses, total como predictor, fuerza de prensión
e interacción inicio × bulbar. La ablación no aceptó ninguna, así que **no entran** en el
predictor lineal.

## 6. Predictores (lista y orden exactos, como en `modelo_web.json` → `variables`)

Todas las continuas entran en **unidades clínicas originales, sin estandarizar ni centrar**.

| # | Variable | Tipo | Unidad / codificación | Referencia o imputación |
|---|---|---|---|---|
| 0 | `const` | intercepto | 1 | — |
| 1 | `vc_ausente` | indicador | 1 si `vc` ausente | — |
| 2 | `peso_pct_cambio_ausente` | indicador | 1 si ausente | — |
| 3 | `dfs_ausente` | indicador | 1 si `dfs` ausente (alias de `meses_desde_inicio_ausente`) | — |
| 4 | `pend_bulbar_ausente` | indicador | 1 si ausente | — |
| 5 | `pend_vc_ausente` | indicador | 1 si ausente | — |
| 6 | `edad_ausente` | indicador | 1 si ausente | — |
| 7 | `bulbar` | continua | puntos (0–12) | mediana del JSON, sin indicador |
| 8 | `respiratoria` | continua | puntos (0–12) | mediana, sin indicador |
| 9 | `vc` | continua | % del previsto | mediana |
| 10 | `peso_pct_cambio` | continua | % (negativo = pérdida) | mediana |
| 11 | `dfs` | continua | puntos/mes | mediana |
| 12 | `pend_bulbar` | continua | puntos/mes | mediana |
| 13 | `pend_vc` | continua | %/mes | mediana |
| 14 | `edad` | continua | años | mediana |
| 15 | `meses_desde_inicio` | continua | meses | mediana (sin indicador propio: lo cubre `dfs_ausente`) |
| 16 | `sexo_mujer` | binaria | 1 mujer, 0 hombre | ref. hombre; ausente → moda del entrenamiento (0) |
| 17 | `vc_SVC` | binaria | 1 si `vc_tipo = SVC` | ref. FVC; 0 si `vc` ausente |
| 18 | `inicio_bulbar` | dummy | 1 si `inicio = bulbar` | ref. `no_bulbar` |
| 19 | `inicio_desconocido` | dummy | 1 si `inicio = desconocido` (o null) | ref. `no_bulbar` |
| 20 | `s` | horizonte | mes 1..12 | sin centrar ni escalar |
| 21 | `s2` | horizonte | s² | sin centrar ni escalar |

Los odds ratios "por 10 años", "por 5 % de pérdida", etc. son **solo de presentación**
(`variables[].unidad_or`). Al predictor lineal entra el valor en la unidad de la columna "Unidad".

## 7. Valores ausentes e indicadores
- Una continua ausente se **imputa con `mediana_imputacion`**.
- El indicador `<var>_ausente` vale 1 **solo si existe en el modelo**. Los que existen son los de
  la lista `indicadores_ausente`: `vc`, `peso_pct_cambio`, `dfs`, `pend_bulbar`, `pend_vc` y
  `edad`.
- `bulbar` y `respiratoria` no tienen indicador (< 1 % de ausentes en el entrenamiento).
- **Alias:** `meses_desde_inicio_ausente` no existe; está fusionado con `dfs_ausente`, que se
  calcula **solo** a partir de la ausencia de `dfs`.
- `inicio desconocido` es una **categoría**, no un ausente.

## 8. Predictor lineal y probabilidades mensuales

Para `k ∈ {1,2,3,4}` y `s = 1…12`, con `x(s)` el vector de diseño de §6 (que incluye `const`, `s`
y `s²`):
```
η_k(s) = Σ_j β_jk · x_j(s)          (β_jk = coeficientes[categoria_k][variable_j])
p_k(s) = exp(η_k(s)) / (1 + Σ_m exp(η_m(s)))    p_0(s) = 1 / (1 + Σ_m exp(η_m(s)))
```
Para que sea numéricamente estable, se resta `max(0, η_1..η_4)` antes de exponenciar.

## 9. Incidencia acumulada
```
S(0) = 1;  S(s) = S(s−1) · p_0(s);  CIF_k(H) = Σ_{s≤H} S(s−1) · p_k(s)   (H = 1..12)
```

Salidas:
- `CIF_k(3)`, `CIF_k(6)`, `CIF_k(12)` y la curva completa H = 1..12;
- **P(respiración antes o a la vez)** `= CIF_2 + CIF_3`;
- **P(nutrición primero)** `= CIF_1`;
- **P(sin evento)** `= S(H)`.

Siempre se cumple: `S(H) + Σ CIF_k(H) = 1` (comprobado < 1e-12) y CIF no decreciente.

## 10. Explicaciones
- **Contribución frente a la referencia**, en la escala del predictor lineal de cada causa:
  `contrib_jk = β_jk · (x_j − x_ref_j)`. La referencia (`referencia_contribuciones`) es:
  medianas, `sexo_mujer` = moda (0), FVC, `no_bulbar` e indicadores a 0. El horizonte se excluye.
  No es aditiva en probabilidad.
- **Cambio entre dos visitas válidas A y B:** `Δη_k = Σ_j β_jk (x_j^B − x_j^A)`, con el mismo `s`,
  así que el horizonte se cancela. Los golden incluyen `delta_eta_visita0_a_1`.
- **Escenarios:** son comparaciones de perfiles (asociación), nunca efectos causales.

## 11. Avisos (códigos y textos en `modelo_web.json` → `avisos`; catalán pendiente de revisión)

| Código | Condición exacta |
|---|---|
| `no_aplica` | §3: evento en la visita o en una anterior |
| `sin_dfs` | `dfs` ausente (sin inicio plausible, sin total o meses ≤ 0) |
| `fuera_rango` | variable continua fuera de `[p1, p99]` del entrenamiento (uno por variable) |
| `dato_antiguo` | hay una capacidad vital (o peso aceptado) con día ≤ t0, pero fuera de la ventana de 90 (o 60) días |
| `pendiente_no_calculable` | `pend_bulbar` o `pend_vc` ausente (uno por variable) |
| `autoinforme` | algún registro del día marcado como autoinformado |
| `inicio_no_plausible` | `meses_inicio_primera` dado pero `día_inicio` fuera de [−3650, 0] |
| `peso_salto_descartado` | alguna medida de peso con día ≤ t0 descartada por el filtro de saltos |

`fuera_rango` se evalúa solo en las visitas que aplican.

## 12. Evento siguiente (solo descriptivo)
No hay un modelo individual. Se muestran las cifras poblacionales de Aalen-Johansen de
`modelo_web.json` → `evento_siguiente` (global, inicio bulbar e inicio no bulbar; a 6 y 12 meses),
con la etiqueta "descriptivo; no es una predicción para este paciente". Por ejemplo, a 12 meses:
- tras la gastrostomía, el 35,7 % recibe VNI;
- tras la VNI, el 44,8 % recibe gastrostomía (61,2 % si el inicio es bulbar).

## 13. Rendimiento
Se lee de `web/model/resultados/rendimiento.json` y del resto de JSON agregados. Nunca se escribe
a mano.

## 14. Lo que el modelo NO hace
- Horizonte de más de 12 meses o un "tiempo hasta el evento" puntual.
- Una predicción individual del segundo evento.
- La trayectoria futura de las variables.
- Usar la voz.
- Recomendar tratamientos o estimar efectos causales.

## 15. Equivalencia con Python
- **Referencia:** `src/motor_web.py`, con el diseño y la predicción de `app/motor.py`.
- **Golden:** `web/model/golden/*.json`. Son 72 pacientes sintéticos y 145 visitas que aplican,
  con todos los intermedios: variables derivadas, diseño por mes, η, p, S, CIF, P(resp.), avisos,
  contribuciones y Δη.
- **Tolerancia:** 1e-9 absoluta en cada valor.

## 16. Parámetros numéricos explícitos (`modelo_web.json` → `parametros`)

Todos los umbrales, ventanas, rangos, límites y conversiones que usa el motor son **campos explícitos** de
`parametros`. Es copia literal de `motor_web.PARAMETROS`, la única fuente de números del motor de referencia.
El bloque `reglas` es solo documentación en texto: **la web debe leer los números de `parametros`, nunca de `reglas`**.
`export_web.py` falla si `motor_web.py` (o las funciones que usa de `app/motor.py`) contiene un número distinto
de 0 o 1 fuera de `PARAMETROS`, o si `parametros` no coincide con `PARAMETROS`.
Los avisos enlazan con sus campos en `avisos[].umbral.campos`.

| Campo | Valor | Uso |
|---|---|---|
| `parametros.tiempo.dias_por_mes` | `30.44` | §2, §9 |
| `parametros.tiempo.horizonte_max_meses` | `12` | §2, §9 |
| `parametros.tiempo.dia_primera_visita` | `0` | §2, §9 |
| `parametros.aplicabilidad.gastrostomia_q3_max` | `1` | §3 |
| `parametros.aplicabilidad.gastrostomia_si_q5b_informado` | `true` | §3 |
| `parametros.aplicabilidad.gastrostomia_si_casilla` | `true` | §3 |
| `parametros.aplicabilidad.vni_r3_max` | `3` | §3 |
| `parametros.aplicabilidad.vni_si_casilla` | `true` | §3 |
| `parametros.aplicabilidad.marcas_antes_de_promediar` | `true` | §3 |
| `parametros.aplicabilidad.absorbente` | `true` | §3 |
| `parametros.alsfrs.items` | `["q1", "q2", "q3", "q4", "q5a", "q5b", "q6", "q7", "q8", "q9", "q10", "q11", "q12"]` | §5.1–5.2 |
| `parametros.alsfrs.item_min` | `0` | §5.1–5.2 |
| `parametros.alsfrs.item_max` | `4` | §5.1–5.2 |
| `parametros.alsfrs.items_bulbar` | `["q1", "q2", "q3"]` | §5.1–5.2 |
| `parametros.alsfrs.items_respiratoria` | `["q10", "q11", "q12"]` | §5.1–5.2 |
| `parametros.alsfrs.items_total` | `["q1", "q2", "q3", "q4", "q5", "q6", "q7", "q8", "q9", "q10", "q11", "q12"]` | §5.1–5.2 |
| `parametros.alsfrs.q5_orden` | `["q5a", "q5b"]` | §5.1–5.2 |
| `parametros.alsfrs.total_min` | `0` | §5.1–5.2 |
| `parametros.alsfrs.total_max` | `48` | §5.1–5.2 |
| `parametros.alsfrs.agregado_mismo_dia` | `"media"` | §5.1–5.2 |
| `parametros.capacidad_vital.intento_min_pct` | `10` | §5.3 |
| `parametros.capacidad_vital.intento_max_pct` | `200` | §5.3 |
| `parametros.capacidad_vital.agregado_intentos` | `"max"` | §5.3 |
| `parametros.capacidad_vital.agregado_mismo_dia_y_tipo` | `"max"` | §5.3 |
| `parametros.capacidad_vital.ventana_dias` | `90` | §5.3 |
| `parametros.capacidad_vital.preferencia_tipo` | `["FVC", "SVC"]` | §5.3 |
| `parametros.peso.minimo_exclusivo` | `0` | §5.4 |
| `parametros.peso.unidades` | `{"kg": "kg", "kilograms": "kg", "lb": "lb", "lbs": "lb", "pounds": "lb"}` | §5.4 |
| `parametros.peso.factor_a_kg` | `{"kg": 1.0, "lb": 0.45359237}` | §5.4 |
| `parametros.peso.unidad_si_ninguna` | `"kg"` | §5.4 |
| `parametros.peso.desempate_unidad` | `"kg"` | §5.4 |
| `parametros.peso.agregado_mismo_dia` | `"media"` | §5.4 |
| `parametros.peso.salto_max_relativo` | `0.3` | §5.4 |
| `parametros.peso.ventana_dias` | `60` | §5.4 |
| `parametros.peso.factor_porcentaje` | `100` | §5.4 |
| `parametros.inicio_sintomas.dia_inicio_min` | `-3650` | §5.5 |
| `parametros.inicio_sintomas.dia_inicio_max` | `0` | §5.5 |
| `parametros.dfs.puntuacion_max` | `48` | §5.6 |
| `parametros.dfs.meses_min_exclusivo` | `0` | §5.6 |
| `parametros.pendientes.ventana_meses` | `6` | §5.7 |
| `parametros.pendientes.ventana_dias` | `182.64000000000001` | §5.7 |
| `parametros.pendientes.minimo_medidas` | `2` | §5.7 |
| `parametros.pendientes.minimo_dias_entre_extremos` | `30` | §5.7 |
| `parametros.pendientes.extremos_incluidos` | `true` | §5.7 |
| `parametros.softmax.restar_max_con_cero` | `true` | §8 |

Notas sobre `app/motor.py` (funciones reutilizadas para el diseño):
- la rama `tramos` de `_horizonte` (3, 6, 7) no se usa, porque `horizonte.forma = cuadratico`;
- el `s = 6` por defecto de `contribuciones` no influye, porque el horizonte se excluye de la contribución.

### 16.1 Verificación de integridad (sha256)

Hay **dos** hashes, con usos distintos:

| Hash | Dónde | Sobre qué | Quién lo usa |
|---|---|---|---|
| **De bytes** | `web/model/modelo_web.json.sha256` | Los **bytes exactos** del archivo `modelo_web.json` tal como está en disco | **La web.** Es el que debe comprobar. |
| De contenido | Campo `sha256` dentro de `modelo_web.json` | Una serialización canónica del objeto (ver abajo) | Python (`export_web.py`), para trazabilidad. |

**Hash de bytes (el que comprueba la web):**
- `modelo_web.json.sha256` tiene el formato de `sha256sum`: `<64 hex en minúsculas>␣␣modelo_web.json` seguido de un salto de línea (LF), en ASCII.
- Se calcula sobre los bytes del archivo **sin ninguna transformación**: no hay que parsear, normalizar ni reformatear.
- El archivo está en UTF-8 **sin BOM**, con finales de línea LF, indentación de 2 espacios, `ensure_ascii=False` (caracteres como `ñ`, `²` o `Δ` en UTF-8, sin escapar) y **sin salto de línea final** (termina en `}`).
- En la web: obtener el archivo como bytes (`ArrayBuffer`) y calcular SHA-256 sobre esos bytes (p. ej., `crypto.subtle.digest('SHA-256', buffer)`); no hacerlo sobre `JSON.stringify` del objeto.
- Se comprueba en línea de comandos con `sha256sum -c modelo_web.json.sha256` en `web/model/`.
- `web/model/.gitattributes` (`* -text`) evita que git convierta los finales de línea, lo que cambiaría los bytes.

**Hash de contenido (campo `sha256`, solo trazabilidad):**
```
objeto = modelo_web.json sin las claves "sha256" y "sha256_nota"
texto  = json.dumps(objeto, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
sha256 = SHA-256(texto codificado en UTF-8), en hexadecimal en minúsculas
```
- `sort_keys=True` ordena las claves de **todos** los objetos, anidados incluidos, por orden de punto de código Unicode. Las listas conservan su orden.
- Separadores sin espacios (`","` y `":"`).
- Cadenas sin escapar salvo lo obligatorio en JSON: comillas, barra invertida y caracteres de control (`\n`, `\t`, `\uXXXX`).
- Números: enteros como enteros (`12`) y floats con `repr` de Python, que es la representación más corta que reproduce el mismo double: `182.64000000000001`, `0.3`, **`11.0`** (los floats enteros llevan `.0`). Python usa notación exponencial fuera de [1e-4, 1e16); en esta versión no hay ningún número en notación exponencial. `NaN` e `Infinity` están prohibidos (`allow_nan=False`); los ausentes son `null`.
- **Aviso:** `JSON.stringify` de JavaScript escribe `11.0` como `11` y usa otros umbrales de notación exponencial, así que recalcular este hash en la web **no** daría el mismo resultado. Por eso la web usa el hash de bytes.

Valores de esta exportación:
- sha256 de **bytes** (`modelo_web.json.sha256`): `c31b52ea38f992328112a585502c03f5dafebfe3550500192c8ff42124db9fbc`
- sha256 de **contenido** (campo `sha256`): `6584449ecd3614dd039895c289007f9977bbe96236a1bb6e329b0dfa937270c3`

## 17. Recalibración por centro (perfil de centro)

**Para qué.** La validación interna-externa muestra que el **orden** de riesgo se mantiene entre
orígenes de pacientes, pero el **nivel** (la incidencia absoluta) puede desviarse hasta ±15 puntos
en la VNI. Un centro puede corregir el nivel con un **perfil de centro**, estimado con sus propios
datos mediante `external_validation/validar.py`, que solo devuelve agregados.

**Fórmula.** Para cada causa `k ∈ {solo_gastrostomia, solo_vni, ambos, muerte}` y **todos** los
meses `s = 1…12`:
```
η_k(s) = Σ_j β_jk · x_j(s) + δ_k        (equivale a sumar δ_k al coeficiente 'const' de la causa k)
```
El resto es igual que en §8–§9 (softmax con "sin evento" como referencia y CIF). Con `δ = 0` el
resultado es **idéntico bit a bit** al modelo sin recalibrar: es la forma de aplicarlo en el motor
(`motor_web.predecir(x, modelo, offsets=δ)`).
- Las contribuciones frente a la referencia (§10) y Δη entre visitas **no cambian**, porque δ se
  cancela.
- No se modifica `modelo_web.json`, cuyo sha256 se conserva: el perfil es un archivo aparte.

**Cómo se estima δ** (en `validar.py`): iteración `δ_k ← δ_k + log(observado_k / predicho_k)` hasta
que la incidencia acumulada predicha media a **12 meses** sea igual a la observada (Aalen-Johansen)
en cada causa con **≥ 20 eventos**. Las demás causas se quedan con `δ_k = 0`.

**Formato del perfil** (esquema JSON en `web/model/perfiles_centro/esquema_perfil_centro.json`):

| Campo | Tipo | Contenido |
|---|---|---|
| `tipo` | `"perfil_centro"` | — |
| `version_formato` | `"1.0"` | — |
| `nombre`, `fecha`, `etiqueta` | texto | Centro o conjunto; fecha ISO; p. ej. "ejemplo sintético, no es un centro real" |
| `modelo_sha256_bytes` | hex (64) | sha256 de **bytes** del modelo al que aplica; debe ser igual a `modelo_web.json.sha256` |
| `delta` | objeto | `{solo_gastrostomia, solo_vni, ambos, muerte}` → δ_k (números) |
| `causas_recalibradas` | lista | Causas con δ estimado (≥ 20 eventos) |
| `n_pacientes` | entero | Pacientes del centro usados |
| `eventos_12m` | objeto | Eventos por causa a 12 m (entero ≥ 20, o `"<20"`) |
| `metodo` | texto | Descripción del método |
| `calibracion` | objeto | Agregados `antes`, `despues_en_muestra` y `despues_validacion_cruzada_2_mitades` (predicho, observado, diferencia y error por grupos de riesgo, por horizonte y causa) |

**Validaciones** (umbrales en `esquema_perfil_centro.json` → `x-reglas-validacion`; plantillas de
los mensajes en es/ca en `x-mensajes-rechazo`). La web **rechaza** el perfil, mostrando el motivo, si:
1. `modelo_sha256_bytes` ≠ `modelo_web.json.sha256`: el perfil es de otra versión del modelo.
2. Algún `|δ_k| > 1,5`. Mensaje: un desplazamiento mayor indica una población demasiado distinta
   de la de entrenamiento; recalibrar el intercepto no basta y habría que **reentrenar** con datos
   de ese centro. Como referencia, el máximo en la validación interna-externa fue 1,21.
3. Una causa con `δ_k ≠ 0` tiene menos de 20 eventos a 12 meses (`"<20"`): la estimación es inestable.
4. `n_pacientes < 20`, o el formato no cumple el esquema.

**Mensajes de rechazo: plantillas y valores aparte.** La validación devuelve, por cada motivo, un
`codigo` (`sha256`, `delta`, `eventos`, `n`, `formato`) y sus `valores` **sin formatear**. El texto
sale de una **plantilla** con marcadores (`x-mensajes-rechazo[codigo][es|ca]`):

| Marcador | Valor | Formato (`x-formato-marcadores`) |
|---|---|---|
| `{causa}` | código de la causa | nombre legible de `x-nombres-causa[idioma][codigo]` |
| `{delta}` | número | 2 decimales y signo siempre (es/ca: `+2,00`) |
| `{delta_max}` | 1.5 | 1 decimal (`1,5`) |
| `{eventos}` | entero o el texto `"<20"` | entero; `"<20"` tal cual |
| `{eventos_min}`, `{n}`, `{n_min}` | enteros | entero |
| `{detalle}` | texto | tal cual |

- La web formatea los números con la configuración regional del idioma activo (es-ES o ca-ES, con
  coma decimal), por ejemplo con `Intl.NumberFormat`.
- Python no formatea los mensajes para la web.
- `web/model/perfiles_centro/ejemplos_rechazo.json` tiene un caso de cada tipo con `codigo_motivo`,
  `plantilla_es`, `plantilla_ca`, `valores` y un `texto_referencia_es/ca` (con coma decimal), que
  sirve solo de referencia para los tests.

**Qué corrige y qué no:**
- **Corrige el nivel** (calibración global). En la validación interna-externa, con validación
  cruzada, la diferencia media entre predicho y observado a 12 meses bajó de 9,5 a 0,4 puntos en
  VNI y de 3,5 a 1,4 en gastrostomía.
- **No corrige la pendiente**, es decir, si el modelo separa demasiado o demasiado poco a los
  pacientes de riesgo alto y bajo: el error por grupos de riesgo de VNI solo bajó de 11,1 a 5,2
  puntos.
- **Apenas cambia la discriminación** (AUC ±0,02).
- **No corrige** que la relación entre las variables y el riesgo sea distinta en el centro: eso
  exigiría reentrenar.

**Archivos para la web:**
- `web/model/perfiles_centro/`:
  - `esquema_perfil_centro.json`;
  - `ejemplo_sintetico.json` (perfil de ejemplo, **sintético, no es un centro real**; δ:
    gastrostomía -0.120, VNI -0.117, ambos y muerte 0);
  - `ejemplos_rechazo.json`.
- `web/model/golden_recalibracion/`: 12 pacientes sintéticos (los mismos de `golden/`) × 3 perfiles
  (δ = 0; δ de los grupos `solo_SVC·mensual` y `otros` de la validación interna-externa), con todos
  los intermedios. Con δ = 0 coinciden bit a bit con `golden/`. Tolerancia 1e-9.
- Se generan con `src/export_recalibracion.py`, que no toca `modelo_web.json` ni `golden/` y
  comprueba que no cambian.

**En la interfaz:** indicar siempre que la predicción está **recalibrada para el centro X** (con su
nombre y fecha) y permitir volver al modelo sin recalibrar.

---

## Cambios respecto al borrador (v1.0)

| § | Borrador | Definitivo (según 01/03) |
|---|---|---|
| 2 | Visitas por fecha | Días desde la primera visita = día 0; las fechas se convierten antes del motor |
| 3 | Aplica si `R3 = 4` y Q3 > 1 / Q5b vacío, en la visita | Aplicabilidad **absorbente**: no aplica si la visita **o cualquier anterior** tiene evento; marcas por registro **antes** de promediar; incluye las casillas gastrostomía/VNI |
| 4 | Peso "plausible [VERIFICAR]" | Solo pesos > 0; unidades kg/lb y deducción sin unidad; sin otro rango (como en 01) |
| 4 | Subescalas sin total → ΔFS ausente | Igual; además, mediciones sin ALSFRS-R sirven para ventanas pero no son landmark |
| 5.1 | Duplicados "promediados [VERIFICAR]" | ALSFRS-R: media de ítems y totales; capacidad vital: **máximo** por día y tipo; peso: media diaria en kg |
| 5.2 | Total "suma si faltan" | Media de los totales dados; si falta, suma de los 12 ítems con Q5 = Q5a o Q5b; fuera de 0–48 → ausente |
| 5.3 | "Máximo del día de FVC; si no, SVC" | **Última FVC en [t0−90, t0]; si no hay, última SVC** en la ventana (no el máximo entre tipos); intentos fuera de 10–200 % descartados individualmente |
| 5 / 5.4 | "Todas las reglas usan solo visitas ≤ t0" | **Excepción explícita:** la unidad deducida de los pesos sin unidad usa toda la historia del paciente (también visitas futuras), como en el entrenamiento. Solo afecta a la unidad, no a los valores; la UI exige la unidad |
| 5.4 | Signo del cambio de peso [VERIFICAR] | **Negativo = pérdida**; filtro de saltos frente al **último aceptado**; referencia = primer aceptado; ventana [t0−60, t0] |
| 5.5 | Plausibilidad del inicio | `día_inicio = −meses·30.44`, plausible en [−3650, 0] |
| 5.6 | `dfs = (48 − total) / max(meses, 1)` | **`(48 − total) / meses`, solo si meses > 0** (sin `max`) |
| 5.7 | "6 meses" [VERIFICAR] | **182.64 días** (6·30.44), extremos incluidos; ≥ 2 medidas y ≥ 30 días; `pend_vc` con la serie diaria FVC-preferente |
| 6 | Lista orientativa y escalas [VERIFICAR] | Lista y orden exactos (22 columnas); unidades clínicas sin estandarizar; referencias: hombre, FVC, `no_bulbar` |
| 7 | Indicadores y alias [VERIFICAR] | Indicadores exactos: vc, peso, dfs, pend_bulbar, pend_vc, edad; bulbar y respiratoria sin indicador; alias `meses_desde_inicio_ausente → dfs_ausente` |
| 8 | Forma del horizonte [VERIFICAR] | `s` y `s²` en bruto (sin centrar ni escalar); intercepto en `const` |
| 11 | 6 avisos | 8 avisos con condiciones exactas (`inicio_no_plausible` y `peso_salto_descartado` son nuevos); textos es/ca en el JSON |
| 15 | Fuente de verdad `app/motor.py` | Fuente de verdad: **01/03**; referencia web: `src/motor_web.py` |
| 16.1 | Un solo sha256 de contenido | Dos hashes: **de bytes** (`modelo_web.json.sha256`, el que verifica la web) y de contenido (campo interno, canonicalización documentada) |
| 17 | — | Sección nueva: recalibración por centro (perfil con δ por causa, validaciones, golden de recalibración) |
| 16 | Umbrales solo en texto | Bloque `parametros` con campos numéricos explícitos (única fuente de números) y comprobación automática |

**Limitación conocida del plan B (app Streamlit, `modelo_FINAL/app/`).** La app no aplica varias
de estas reglas:
- el filtro de saltos de peso;
- la plausibilidad del inicio;
- el descarte de intentos de capacidad vital fuera de 10–200 %;
- la agregación de registros del mismo día y la preferencia FVC sobre SVC en la ventana;
- la aplicabilidad absorbente: solo mira la visita actual.

Con entradas limpias (un registro por día, valores en rango, sin eventos previos) da los mismos
resultados que la web, pero con entradas atípicas puede diferir. La web sigue este documento.

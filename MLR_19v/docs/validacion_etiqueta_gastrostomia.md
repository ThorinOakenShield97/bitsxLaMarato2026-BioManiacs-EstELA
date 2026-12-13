# Validación de la etiqueta de gastrostomía (decisión 12)

Generado por `src/01_preparar_datos.py`.

**Etiqueta evaluada** (slides del reto): primera visita ALSFRS con Q3_Swallowing <= 1 o
Q5b_Cutting_with_Gastrostomy informado. **Referencia**: `F_PROACT_ADVERSEEVENTS.csv`; el tiempo
está en `Start_Date_Delta` (días desde la entrada). Se busca en `Lowest_Level_Term` y en
`Preferred_Term`, sin distinguir mayúsculas. Se usa el primer registro por paciente.

Ojo: el registro de eventos adversos es incompleto (que no haya fila no significa que no haya
gastrostomía), así que esto mide la *sensibilidad* de la regla y su desfase temporal, no la
especificidad. La regla marca 2130 pacientes en total, muchos más que los que tienen
un registro de evento adverso.

Una regla positiva *antes* del registro puede deberse a Q3 <= 1 (disfagia grave) antes de la
colocación del tubo: la regla mezcla "necesidad" y "tubo colocado".

### Definición estricta: "Gastrostomy tube insertion"
- Registros en eventos adversos: 250 (3 sin `Start_Date_Delta`), 239 pacientes.
- Pacientes validables (con tiempo y con visitas ALSFRS): **219** (de ellos 68 en la muestra principal).
- Detectados por la regla del ALSFRS en algún momento: **185 (84.5 %)**.
- Con alguna visita ALSFRS el día de la inserción o después: 190; detectados entre ellos: 94.2 %.
- Desfase (día de la regla − día del evento adverso), en detectados: mediana **20 días** (P25–P75 8 a 42; rango -272 a 871).
- La regla detecta la gastrostomía **antes** del registro: 16; **el mismo día**: 0; **después**: 169.

### Definición amplia: + "Gastrostomy", "Percutaneous endoscopic gastrostomy", "Feeding tube insertion", "Jejunostomy", "Jejunostomy tube insertion", "Gastrojejunostomy"
- Registros en eventos adversos: 602 (3 sin `Start_Date_Delta`), 578 pacientes.
- Pacientes validables (con tiempo y con visitas ALSFRS): **296** (de ellos 79 en la muestra principal).
- Detectados por la regla del ALSFRS en algún momento: **246 (83.1 %)**.
- Con alguna visita ALSFRS el día de la inserción o después: 255; detectados entre ellos: 94.5 %.
- Desfase (día de la regla − día del evento adverso), en detectados: mediana **18 días** (P25–P75 8 a 36; rango -178 a 871).
- La regla detecta la gastrostomía **antes** del registro: 18; **el mismo día**: 0; **después**: 228.

### Variantes de texto encontradas (nº de registros)
| Término | Lowest_Level_Term | Preferred_Term |
|---|---|---|
| Gastrostomy | 312 | 324 |
| Gastrostomy tube insertion | 250 | 246 |
| Jejunostomy | 17 | 17 |
| Feeding tube insertion | 12 | 0 |
| Gastrostomy tube site complication | 9 | 9 |
| Percutaneous endoscopic gastrostomy | 8 | 0 |
| Feeding tube complication | 8 | 0 |
| Gastrostomy tube site reaction | 3 | 0 |
| gastrostomy | 1 | 1 |
| Jejunostomy tube insertion | 1 | 0 |
| Feeding tube dislodgment | 1 | 0 |
| Gastrostomy failure | 1 | 1 |
| Gastrojejunostomy | 1 | 0 |
| Feeding tube user | 1 | 1 |
| PERI-PEG GRANULOMA | 0 | 1 |

Las complicaciones ("site complication", "failure", "dislodgment", granuloma...) no se cuentan
como inserción.

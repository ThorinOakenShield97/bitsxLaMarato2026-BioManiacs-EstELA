# Decisiones del modelo – Reto 1 ELA (bitsxLaMarató 2026)
 
## Enfoque
- Python + Claude Code en VS Code. Lo prioritario es entender y explicar el modelo, no copiar Lizio.
- Modelo: riesgos competitivos en tiempo discreto = regresión logística multinomial persona-mes.
  Salida por intervalo: 0 sin evento, 1 solo gastrostomía, 2 solo VNI, 3 ambos en el mismo intervalo, 4 muerte.
- Salidas: incidencia acumulada a 3/6/12 meses de cada evento, recalculadas en cada visita (landmark = cada visita).
  - P(respiración antes o a la vez que nutrición) = P(solo VNI) + P(ambos) → conviene adelantar la gastrostomía.
  - P(nutrición primero) = P(solo gastrostomía).
- Extra opcional: segundo modelo para el evento siguiente (gastrostomía → VNI y VNI → gastrostomía).
 
## Espaciado observado en PRO-ACT
- ALSFRS: 9.751 pacientes (6.144 con ALSFRS-R), mediana 8 visitas, cada ~31 días, seguimiento mediano 307 días (P75 429).
- FVC: 8.467 pacientes, cada ~42 días, P25 del seguimiento 14 días (muchos solo basal).
- SVC: 3.032 pacientes, muy frecuente. Peso: 9.616 pacientes, cada ~33 días.
 
## Decisiones
1. Intervalo de 1 mes (permite cualquier horizonte; 4/8/12 m para ASSESS ALL ALS).
2. Horizonte principal 6 meses; secundario 12 meses.
3. Muestra: 6.144 pacientes con ALSFRS-R (ítem 12). Sensibilidad solo-gastrostomía con los 9.751.
4. Capacidad vital = FVC%, si no SVC% (columna vc_tipo). Arrastre hasta 90 días; peso hasta 60 días.
5. Valores ausentes: NaN + indicador, sin eliminar filas.
6. Tiempo cero = entrada al ensayo. Muerte cuenta como evento si ≤ 1 mes tras la última visita; si no, censura.
7. Excluir pacientes con gastrostomía o VNI en la primera visita, o con una sola visita.
8. Gastrostomía y VNI en la misma visita → categoría propia "ambos" (decidido el 11/12).
 
## Validación
- Interna: partición por paciente; AUC dependiente del tiempo y calibración a 6 y 12 meses.
- Externa: ASSESS ALL ALS (syn78805407) con el modelo ya entrenado, sin reentrenar.
 
## Voz
- VOC-ALS → modelo voz → subescala bulbar; se usa como entrada entre visitas.
- Medir la pérdida de AUC sustituyendo la bulbar real por una con el error del modelo de voz.
 
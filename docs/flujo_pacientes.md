# Diagrama de flujo de pacientes (TRIPOD)

Generado por `src/01_preparar_datos.py`. Fuente: PRO-ACT (`F_PROACT_ALSFRS.csv`).

```
Registros ALSFRS: 85,096  (188 sin ALSFRS_Delta, descartados)
Pacientes con >= 1 visita ALSFRS: 9,751
│
├── Sin ningún ítem ALSFRS-R (R1-R3): 3,607  → solo análisis de sensibilidad
│
└── Con ALSFRS-R: 6,144
    ├── Excluidos: una sola visita: 327
    ├── Excluidos: gastrostomía o VNI en la primera visita: 665
    │
    └── MUESTRA PRINCIPAL: 5,152 pacientes, 48,672 visitas
        Primer evento:
          solo gastrostomía ..... 589
          solo VNI .............. 1,132
          ambos (misma visita) .. 157
          muerte ................ 145
          censurados ............ 3,129

Sensibilidad (solo gastrostomía, todos los pacientes): 9,751
    ├── Excluidos: una sola visita: 401
    ├── Excluidos: gastrostomía en la primera visita: 458
    └── Incluidos: 8,892 pacientes (271 con VNI basal; 3,469 con VNI basal no observable)
        gastrostomía 1,648 · muerte 487 · censurados 6,757
```

Notas:
- Gastrostomía: Q3_Swallowing <= 1 o Q5b informado. VNI: R_3 <= 3. Son tratamientos
  recibidos, no necesidad clínica.
- Muerte cuenta como evento solo si ocurre <= 1 mes (30,44 días) después de la última visita
  ALSFRS sin gastrostomía/VNI previa; si no, el paciente se censura en la última visita.
- Gastrostomía y VNI en la misma visita = categoría "ambos".

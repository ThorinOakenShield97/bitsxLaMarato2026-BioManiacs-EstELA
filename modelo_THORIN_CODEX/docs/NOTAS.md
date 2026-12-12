# Notas de implementación

- Modelo mensual de riesgos competitivos basado en persona-mes.
- Partición 80/20 por paciente, semilla 42; imputación aprendida en train.
- `MNLogit` produjo una matriz singular en ambos intentos; se añadió respaldo multinomial L2.
- Se generaron métricas para landmark de primera visita y todas las visitas anteriores al evento.
- Las salidas son agregadas. Los datos de entrada y predicciones individuales quedan en `data/processed/`, ignorado por Git.

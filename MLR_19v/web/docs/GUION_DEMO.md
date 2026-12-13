# Demo del portal de ELA en 90 segundos

## Antes de presentar

Con las dependencias ya instaladas, ejecuta desde la raíz del repositorio

```bash
cd modelo_FINAL/web
npm run build && npm run preview -- --host 127.0.0.1 --port 4173 --strictPort
```

Abre [Modo demostración](http://127.0.0.1:4173/#demo) en castellano. Mantén la terminal abierta. La aplicación se sirve desde este equipo y funciona sin internet. Para abrir o recargar la página hace falta el servidor local. Usa solo los datos sintéticos.

## Recorrido

**0–12 s · Modo demostración**  
Selecciona **Jordi** y señala la etiqueta de datos sintéticos.

> Jordi es un caso simulado de inicio espinal. Su capacidad vital ha descendido y conserva la función bulbar. Vamos a ver cómo cambia la estimación entre visitas.

**12–30 s · Cambios entre visitas**  
Conserva la primera y la última visita. Señala la fila respiratoria y después la variable con mayor contribución para la causa seleccionada.

> La tabla muestra cuánto cambia la probabilidad en puntos porcentuales. Las contribuciones explican el cambio del predictor del modelo. No se pueden sumar como probabilidades ni demuestran causalidad.

**30–47 s · Paciente y familia**  
Señala los pictogramas de seis y doce meses. Lee una frecuencia de la pantalla.

> Cada figura representa a una de cien personas en una situación parecida. Estas frecuencias ayudan a plantear preguntas al equipo. No sabemos con certeza qué ocurrirá en el caso de Jordi.

**47–72 s · Perfil de centro**  
Pulsa **Modelo original** y **Aplicar ejemplo sintético**. Comprueba el nombre en la cabecera. Abre **Predicción profesional**, activa **Vista profesional de investigación** y muestra las dos columnas.

> Seguimos viendo los mismos datos de Jordi. Aquí comparamos la estimación original con la ajustada para un centro ficticio. El perfil se comprueba y se aplica en este dispositivo.

Para ensayar la carga desde archivo, usa **Cargar perfil local (JSON)** y selecciona `model/perfiles_centro/ejemplo_sintetico.json` en lugar del botón de ejemplo.

**72–90 s · Panel científico**  
Abre **Validación interna-externa** y señala **Cambio de calibración tras el ajuste por centro**.

> El modelo discrimina de forma estable entre poblaciones, pero la calibración absoluta varía: un centro nuevo debe recalibrar antes de usarlo. Estos resultados de investigación proceden de validación cruzada. Puede persistir error entre grupos de riesgo.

## Al terminar

Pulsa el nombre del perfil, **Volver al modelo original** y **Reiniciar**. Para cerrar el servidor local, pulsa Ctrl+C en la terminal.

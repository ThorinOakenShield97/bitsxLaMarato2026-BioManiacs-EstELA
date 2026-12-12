# Propuesta de portal web: visita compartida

**Estado:** propuesta de producto; todavía no es una especificación técnica ni una autorización
para uso clínico.

## Propósito

Crear una herramienta web sencilla para que el neurólogo, la persona con ELA y su familia puedan
entender juntos cómo se relacionan los riesgos de gastrostomía, VNI y muerte en los próximos
meses. La pregunta central será:

> ¿Es más probable que la respiración empeore antes o a la vez que la nutrición, y conviene hablar
> pronto de las opciones de gastrostomía?

El portal debe apoyar una conversación y explicar las estimaciones. No decide si un tratamiento es
necesario ni lo recomienda automáticamente.

## Principios de diseño

- **Una visita, dos niveles de explicación.** El profesional prepara y revisa los datos; después
  puede mostrar una vista clara y comprensible para conversar con la persona y su familia.
- **Responder primero a la pregunta.** La primera pantalla muestra la probabilidad de respiración
  antes o a la vez que nutrición, además de las probabilidades de gastrostomía primero, VNI primero,
  ambos y muerte antes de esos tratamientos.
- **Actualizar con cada visita.** Un nuevo registro clínico inicia una nueva predicción con los
  datos actuales. El portal debe distinguir el riesgo de cada visita de la evolución de la persona.
- **Lenguaje cotidiano y accesibilidad.** Evitar siglas sin explicar, jerga estadística, semáforos
  y depender solo del color. Funcionar en móvil, con texto legible, contraste suficiente y controles
  grandes. Preparar castellano y catalán.
- **Mostrar incertidumbre y límites.** La discriminación respiratoria interna es moderada (AUC
  alrededor de 0,70), y el modelo aún necesita validación externa. Los porcentajes no deben
  presentarse como certezas individuales.
- **Privacidad desde el prototipo.** Usar casos ficticios en demostraciones. Por defecto, no guardar
  ni enviar los valores introducidos; no cargar ejemplos con datos reales de pacientes.

## Recorrido propuesto

```mermaid
flowchart LR
    A[Preparar los datos de la visita] --> B[Comprobar criterios y datos ausentes]
    B --> C[Calcular los riesgos]
    C --> D[Vista compartida: paciente y familia]
    C --> E[Detalle clínico]
    D --> F[Preguntas para conversar]
    E --> F
    F --> G[Nueva visita: actualizar estimación]
    G --> A
```

### 1. Preparar la visita

El profesional introduce los datos que el modelo ya necesita: subescalas bulbar y respiratoria,
capacidad vital y tipo de medición, cambio de peso, ΔFS, pendientes, edad, duración de síntomas,
sexo e inicio de síntomas. La aplicación comprueba primero si ya se cumple un criterio de evento,
si falta un dato clave o si la predicción tiene una limitación conocida.

La persona y su familia no deberían tener que calcular ΔFS, pendientes ni otras medidas clínicas.
Esta pantalla puede ofrecer definiciones breves y recordar qué valor se está usando y de qué visita
procede.

### 2. Ver el resultado juntos

La pantalla principal debe mostrar en este orden:

1. **Respuesta principal:** riesgo de que la respiración empeore antes o a la vez que la nutrición,
   a 3, 6 y 12 meses.
2. **Qué puede ocurrir primero:** gastrostomía, VNI, ambos en el mismo intervalo, muerte antes de
   esos tratamientos o ningún evento observado.
3. **Evolución temporal:** una línea de tiempo o dos carriles —respiración y nutrición— que ayuden
   a comparar el orden probable de los eventos. La muerte debe aparecer como evento competitivo.
4. **Cómo leerlo:** una explicación breve de que son probabilidades estimadas a partir de personas
   similares de PRO-ACT, no un pronóstico seguro para una persona concreta.

No usar una alarma roja, un semáforo ni un umbral de acción clínica hasta que exista una política
validada y acordada por profesionales y pacientes.

### 3. Abrir el detalle clínico

El profesional puede desplegar los valores utilizados, los datos ausentes, los criterios de
evento y los límites metodológicos. Si falta ΔFS, debe aparecer el aviso de menor fiabilidad de
las predicciones respiratorias. También debe quedar visible que las etiquetas de PRO-ACT reflejan
tratamientos registrados, no el momento en que eran clínicamente necesarios.

Una explicación de variables puede describir qué datos influyen en la estimación del modelo, pero
no debe presentar asociaciones como causas ni como recomendaciones.

### 4. Cerrar con una conversación útil

El portal puede sugerir preguntas neutrales, por ejemplo:

- ¿Qué cambios en respiración, deglución o peso queremos revisar antes de la próxima visita?
- ¿Qué señales justificarían volver a hablar antes de gastrostomía o VNI?
- ¿Qué preferencias o preocupaciones quiere compartir la persona?

La decisión clínica sigue perteneciendo a la persona y su equipo; la aplicación facilita que la
conversación sea más informada.

## Actualización entre visitas

El modelo calcula una nueva predicción al introducir los datos de otra visita. Una futura vista de
trayectoria podría comparar esas estimaciones y mostrar qué cambió en los datos y en los riesgos.
Para el primer prototipo, usar trayectorias sintéticas o mantener el historial solo durante la
sesión. Guardar historiales reales requerirá una decisión separada sobre consentimiento, seguridad,
responsabilidades y almacenamiento; no debe añadirse de forma implícita.

## Forma del producto

Se propone un portal web adaptable a móvil, instalable como aplicación web progresiva si aporta
valor. El primer prototipo puede ejecutar el cálculo en el navegador usando el JSON de coeficientes
del modelo, sin una cuenta ni un servidor que almacene los valores clínicos. La implementación
técnica se elegirá cuando se apruebe el alcance; esta propuesta no prescribe un framework.

## MVP para enseñar al jurado

1. Página inicial que explica la pregunta clínica y los límites en dos o tres frases.
2. Preparación de una visita con los datos del modelo y validaciones básicas.
3. Resultado compartido en lenguaje sencillo, con riesgos a 3, 6 y 12 meses y una visualización de
   la secuencia nutrición/respiración.
4. Panel clínico desplegable con valores, faltantes y avisos.
5. Preguntas neutrales para guiar la conversación.
6. Casos de demostración completamente ficticios, adaptables a móvil y con castellano/catalán.

## Criterios para considerar que funciona

- Pacientes y familiares pueden explicar con sus palabras qué significan los porcentajes y qué no
  significan.
- El profesional puede introducir una visita y revisar el resultado sin ayuda técnica.
- La pantalla distingue correctamente gastrostomía primero, VNI primero, ambos y muerte.
- Los datos ausentes y el aviso por falta de ΔFS son visibles, pero no bloquean una conversación
  cuando la predicción sigue siendo aplicable.
- La interfaz no promete necesidad clínica, certeza ni beneficio terapéutico.
- Una demo no expone datos personales ni conserva entradas reales.

## Diferenciación

La propuesta se diferencia por poner la **visita compartida** en el centro: una misma estimación,
primero explicada de forma sencilla y luego disponible con el detalle clínico. La innovación no
depende de añadir más predictores o más gráficos, sino de mostrar la secuencia entre nutrición y
respiración de manera comprensible y útil para preparar una conversación.

## Límites actuales

- El modelo se entrenó con PRO-ACT y todavía no se ha validado externamente.
- Sus desenlaces representan tratamientos registrados, no necesidad clínica.
- La AUC de VNI y respiración es moderada.
- La herramienta no debe usarse para tomar decisiones automáticas ni sustituir el juicio clínico,
  las preferencias de la persona o una evaluación médica.

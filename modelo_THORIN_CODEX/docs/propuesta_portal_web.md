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



La propuesta tiene una madurez de diseño clínico poco habitual: acierta al centrar el producto en la **visita compartida**, evita la trampa de los semáforos o recomendaciones automáticas y resuelve la privacidad desde el origen ejecutando el JSON de coeficientes en el propio navegador. Antes de pasar a especificación técnica, hay **cinco puntos concretos de comunicación médica y UX** que marcarán la diferencia entre un buen concepto y una herramienta realmente usable en consulta.

## Lo que ya funciona muy bien

* **Arquitectura sin servidor para el MVP:** Calcular en el navegador a partir de `results/modelo_coeficientes.json` elimina de golpe el problema legal y técnico de enviar datos clínicos a un backend.
* **Separación en dos capas:** Preparar los datos aparte y mostrar después una vista limpia para paciente y familia —con el panel clínico desplegable— respeta el ritmo real de una consulta de neurología.
* **Honestidad metodológica integrada en el producto:** Asumir de frente el AUC respiratorio moderado (~0,70), el aviso por ausencia de $\Delta\text{FS}$ y la distinción entre tratamiento registrado y necesidad clínica blindará el proyecto ante preguntas del jurado médico de IDIBELL.
* **Adaptación local:** Prever castellano y catalán desde el inicio y añadir preguntas neutrales para cerrar la visita conecta el prototipo con la realidad asistencial.

---

## 5 puntos clave a afinar antes de construir

### 1. Controlar cómo aparece la mortalidad en la vista compartida (crítico)

En la sección *Ver el resultado juntos* propones mostrar explícitamente la probabilidad de **muerte antes de esos tratamientos** en la primera pantalla y en la línea temporal. Aunque el modelo **debe** calcularla como riesgo competitivo para no sesgar las probabilidades de PEG y VNI, mostrar un porcentaje de fallecimiento por defecto al girar la pantalla hacia el paciente y su familia puede bloquear emocionalmente la consulta e impedir hablar con calma de la gastrostomía.

* **Ajuste recomendado:** En el panel clínico del neurólogo la mortalidad aparece siempre desglosada. En la vista compartida, añade un interruptor previo controlado por el profesional (p. ej., *"Incluir estimación de fallecimiento en la vista compartida"*, desactivado por defecto) que permita adaptarlo a lo que cada persona quiera saber. Cuando esté oculto, la pantalla sigue manteniendo intactas las probabilidades reales de PEG y VNI sin inflarlas, agrupando el resto de escenarios de forma neutra y transparente en el pie explicativo.

### 2. No pedir cálculos derivados al neurólogo en "Preparar la visita"

La propuesta indica introducir cambio de peso, $\Delta\text{FS}$ y pendientes. En una consulta real nadie tiene tiempo de calcular pendientes mensuales a mano y hacerlo introduce errores.

* **Ajuste recomendado:** Pedir **datos clínicos crudos** (ítems o subescalas del ALSFRS-R actual, peso actual y basal, FVC/SVC actual, fecha o meses desde inicio de síntomas y, opcionalmente, una visita previa) para que el navegador calcule automáticamente $\Delta\text{FS}$, porcentaje de pérdida de peso y pendientes, con opción de edición manual si el clínico ya trae el valor calculado.
* **Ventaja adicional:** Leer los ítems crudos permite disparar de forma automática las reglas de exclusión ($Q3 \le 1$, $Q5b$ informado o $R_3 \le 3$) antes de calcular, evitando que se ejecute el modelo sobre alguien que ya alcanzó el evento.

### 3. Separar "orden probable" de "magnitud del riesgo" y evitar falsa precisión

Con un AUC respiratorio cercano a 0,70, mostrar cifras como `23,4 %` transmite una precisión que el modelo no tiene. Además, la pregunta central tiene dos mitades que conviene no confundir:

* **Magnitud absoluta:** Si el riesgo a 6 meses es 4 % VNI y 2 % gastrostomía, decir que "la respiración empeorará antes" suena más urgente de lo que indica un 94 % de probabilidad de seguir sin eventos. La visualización debe dejar ver primero cuánto peso tiene *"sin evento en este periodo"* y después el equilibrio entre respiración y nutrición.
* **Formato comprensible (frecuencias naturales + rango):** En lugar de porcentajes con decimales, expresa el resultado redondeado y traducido a personas (*"De cada 100 personas con datos similares, en los próximos 6 meses unas 18 recibieron VNI antes o a la vez que gastrostomía y unas 9 recibieron gastrostomía primero"*), acompañado de un rango o banda visual de incertidumbre cuando exista intervalo de confianza disponible.

### 4. Accesibilidad específica para ELA y salida para llevar a casa

La accesibilidad móvil y el contraste son un buen punto de partida, pero en ELA hay dos necesidades propias del perfil de usuario:

* **Interacción sin ratón fino:** Evitar *tooltips* que dependan de pasar el cursor por encima (*hover*), garantizar navegación completa por teclado/pulsador y mantener las pantallas con desplazamiento mínimo para personas con fatiga motora o usuarios de seguimiento ocular.
* **Hoja resumen imprimible (sin guardar datos):** Un botón *"Generar resumen de la visita (PDF / imprimir)"* creado 100 % en el navegador con la explicación en lenguaje sencillo y las preguntas acordadas para la próxima visita. La familia rara vez retiene números durante una consulta intensa, y así se llevan algo útil sin comprometer la privacidad.

### 5. Definir los 4 casos sintéticos de la demo desde ya

En la presentación al jurado el portal convencerá si demuestra en dos minutos cómo cambia la conversación según el perfil clínico. Conviene diseñar cuatro casos ficticios contrastados que cubran las reglas de negocio del modelo:

| Caso ficticio | Perfil clínico | Qué demuestra en la demo |
| --- | --- | --- |
| **1. Riesgo respiratorio prioritario** | Inicio espinal, caída reciente de FVC/SVC, deglución todavía aceptable | Responde a la pregunta central: la VNI llega antes, motivo para abrir pronto la charla sobre PEG |
| **2. Riesgo nutricional prioritario** | Inicio bulbar, pérdida de peso progresiva, capacidad vital conservada | Muestra el patrón opuesto (gastrostomía primero) y cómo cambia el gráfico de dos carriles |
| **3. Riesgo bajo a corto plazo** | Evolución lenta, valores preservados | Demuestra que el portal no alarma innecesariamente cuando el horizonte a 6 meses es mayoritariamente estable |
| **4. Datos incompletos** | Sin $\Delta\text{FS}$ o sin FVC reciente | Prueba el aviso no bloqueante de menor fiabilidad respiratoria y la transparencia del panel clínico |

---

## Nota práctica sobre la elección técnica del MVP

Dado que la propuesta apuesta por ejecución local en navegador a partir del JSON de coeficientes, soporte móvil, bilingüismo (castellano/catalán) y cero envío de datos a servidor, una **aplicación web estática ligera** (HTML/CSS/JS o React/Vite compilado a estático) encaja bastante mejor que Streamlit para este portal: carga al instante en móvil, funciona sin conexión como PWA si se desea y garantiza de verdad que ningún dato clínico sale del dispositivo del profesional.
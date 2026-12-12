# XGBoost de siete variables para PRO-ACT

Prototipo de investigación del reto de gastrostomía en ELA. Esta carpeta se puede copiar entera a otro repositorio. Contiene el modelo reducido M3 ya ajustado, sus transformaciones y el código de entrenamiento y evaluación. No incluye datos de pacientes. Funciona localmente sin conexión una vez instaladas las dependencias.

## Arranque rápido

Probado en Linux x86-64 con Python 3.14 y XGBoost para CPU. Desde esta carpeta:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python predict.py
python -m unittest -v
```

El ejemplo es ficticio. Para otra visita, crea un JSON con las mismas claves que example.json y ejecuta `python predict.py visita.json`. Usa números sin unidades, o null si se desconoce una medida. No incluyas identificadores. En Python:

```python
from predict import Model
modelo = Model()
visita = dict(edad=62, meses_inicio=18, bulbar=9, respiratoria=6,
              motora=15, vc=70, cambio_peso=-6)
print(modelo.predict(visita)["6m"])
```

## Siete entradas

| Campo | Definición exacta |
|---|---|
| edad | Edad en años de la ficha basal |
| meses_inicio | Días desde los primeros síntomas hasta la visita divididos por 30,44 |
| bulbar | Suma de Q1, Q2 y Q3 ALSFRS-R, de 0 a 12 |
| respiratoria | Suma de disnea y ortopnea R1 + R2, de 0 a 8. Se excluye R3 |
| motora | Suma Q4 + Q6 + Q7 + Q8 + Q9, de 0 a 20. Se excluye Q5 |
| vc | Porcentaje previsto de FVC más reciente en 90 días. En su ausencia se usa SVC. Máximo válido de los intentos de cada registro entre 10 y 200, promediado por día. Introducir 70 para el 70 % |
| cambio_peso | 100 × (peso actual / primer peso válido − 1). Una pérdida del 6 % se escribe −6. Último peso de hasta 60 días, con unidades y valores entre 20 y 300 kg. Si el cambio supera ±30 %, usar null |

Si falta un componente, enviar null para toda la subescala. Reevaluar desde cada visita usando solo su historia previa. La entrada presupone que aún no se ha registrado ninguno de los eventos. No usar tras la primera intervención. No introducir el total ALSFRS-R en lugar de las sumas parciales.

## Salida

Cada horizonte (3, 6 o 12 meses) contiene cinco probabilidades excluyentes entre 0 y 1. Se estima qué se registra primero. Gastrostomía se aproxima por Q3 ≤ 1 o Q5b informado. Ventilación se aproxima por R3 ≤ 3 e incluye ventilación invasiva. Ambas indica primera detección conjunta en una visita. Se considera muerte confirmada con fecha hasta 30,44 días después del último control y sin intervención previa. Sin evento representa supervivencia libre de estas señales hasta el horizonte. Se desconoce la fecha exacta entre visitas.

El archivo artifacts/model.ubj contiene los árboles en formato nativo y artifacts/config.json las medianas, los indicadores de ausencia, el escalado y los cortes. Cada visita produce 7 valores imputados, 7 indicadores y dos términos temporales (mes/12 y su cuadrado). El modelo combina riesgos mensuales competitivos con las variables de la visita fijas. Model.risks acepta una matriz en el orden de FEATURES y devuelve personas × 12 meses × 5 categorías. Para validar las entradas de una visita usa Model.predict.

La opción `python predict.py --umbrales` añade una etiqueta experimental solo a seis meses. Si ninguna probabilidad de evento supera o iguala su corte, devuelve sin evento. Si hay varias, elige el mayor cociente probabilidad/corte. Los cortes de gastrostomía, ventilación, ambas y muerte son 0,315, 0,220, 0,075 y 0,135. Se optimizaron por F1 individual en la primera visita de validación. La etiqueta puede diferir de la clase más probable. No modifica los riesgos ni constituye una recomendación clínica.

## Reentrenamiento opcional

Se necesita acceso propio a la entrega PRO-ACT 2026_07_28_PROACT_ALL_FORMS. Indica el directorio que contiene los siete CSV F_PROACT_ con sufijos ALSFRS, DEATHDATA, DEMOGRAPHICS, ALSHISTORY, FVC, SVC y VITALSIGNS. No hace falta copiar estos datos al repositorio.

```bash
python train.py /ruta/2026_07_28_PROACT_ALL_FORMS
```

Se generan model.ubj, config.json y metrics.csv en retrained/. Para cargar la nueva versión usa `Model("retrained")`. Se validan las huellas de partición, las predicciones sobre 7.526 visitas y los cortes respecto al modelo incluido. Otros datos o versiones de librerías pueden impedir la reproducción exacta. La versión incluida usa 2.404 personas en ajuste y 1.031 en validación, semilla 2026. Se reconstruye la partición de 5.152 personas y se reservan 1.717 fuera del ajuste y la evaluación de esta versión. Los datos se leen únicamente en local.

El entrenamiento usa todas las visitas anteriores al primer evento o censura. Cada visita aporta intervalos mensuales completos y, si procede, el intervalo donde se detecta el evento, hasta 12 meses. Cada visita pesa una vez al evaluar. Ajuste por censura mediante Kaplan-Meier marginal y pesos inversos normalizados. La AUC macro promedia cinco AUC de una clase frente al resto. El Brier suma errores cuadrados de las cinco clases. La F1 macro de metrics.csv utiliza la clase más probable. El F1 de cortes usa solo la primera visita.

En validación interna a seis meses, 4.844 visitas evaluables de 836 personas dieron AUC macro 0,8230 y Brier 0,34266. Se reutilizó esta validación para elegir variables y cortes. Son resultados exploratorios, sin validación externa. Las señales pueden reflejar prácticas de tratamiento y disponibilidad de datos. El modelo no identifica el momento óptimo de una intervención.


## Aplicación de demostración

Interfaz Streamlit en `app/` con tres vistas: «Neurólogo», «Paciente y familia» y «Sobre el modelo». `app/motor.py` adapta `predict.Model` sin depender de Streamlit: calcula las siete entradas de cada visita con los datos disponibles hasta ese día, comprueba la elegibilidad antes de predecir (deja de calcular desde la primera gastrostomía, Q3 ≤ 1, Q5b, asistencia ventilatoria o Q12 ≤ 3) y devuelve horizontes y curvas. Los casos de `app/ejemplos.py` son ficticios. Lo introducido vive solo en la sesión. No lee datos clínicos ni necesita conexión.

```bash
python -m pip install -r requirements-app.txt
python -m unittest -v          # incluye test_app.py: adaptador y recorridos de la interfaz
python -m streamlit run app/app.py --server.address localhost --server.port 8501
```

Ejecutar desde esta carpeta para que se aplique `.streamlit/config.toml`. La fuente Atkinson Hyperlegible Next (licencia OFL, `app/static/fonts/OFL.txt`) se sirve en local.

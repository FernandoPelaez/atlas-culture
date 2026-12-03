# Atlas Culture

Atlas Culture ayuda a los equipos de museos del INAH a planificar personal, actividades y atención a visitantes. Permite consultar visitas mensuales y estimar si la afluencia de un recinto será baja, media o alta con respecto a su propia historia. Corresponde a la categoría académica **04 · Cultura**.

El modelo entregado logra **60,44 % de exactitud** en la prueba cronológica. La meta académica es 80 %. Una referencia que repite el conteo del mismo mes del año anterior llega a 70,63 %. La clase media concentra la principal dificultad. [Evaluación y matriz de confusión](docs/modelo.md)

## Ejecutar en Windows

Desde la raíz del proyecto, inicia la aplicación con el entorno local preparado.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Streamlit indica la dirección local en la terminal. La aplicación incluye el modelo y el historial procesado, por lo que se puede consultar sin entrenar ni configurar Groq.

En una copia nueva del proyecto, crea el entorno e instala las dependencias antes de iniciar.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Se verificaron en Windows con Python 3.14.7 y pip 26.2.1 las versiones fijadas de pandas, NumPy, SciPy, scikit-learn, threadpoolctl, Streamlit, Plotly y HTTPX. HTTPX llama a los endpoints oficiales de Groq. [Dependencias](requirements.txt)

## Consultar el sistema

| Pantalla | Operación |
|---|---|
| Inicio | Elegir sección en el selector de navegación principal. |
| Dashboard | Elegir año y consultar visitas registradas, recintos, cobertura y tendencia mensual. |
| Predicciones | Elegir estado, año, museo y mes. Generar el nivel, consultar las tres probabilidades, los umbrales del recinto y la mediana histórica del mes. |
| Análisis histórico | Filtrar por estado, museo y año. Consultar el gráfico, elegir un mes y leer por separado nacionales, extranjeros y total. |

El corte de la fuente es septiembre de 2026. El pronóstico cubre **octubre de 2026 a septiembre de 2027** para **101 recintos de 31 estados**. El histórico reúne 110 recintos. La disponibilidad para pronóstico depende del historial de cada recinto. [Fuente y tratamiento de datos](docs/datos.md)

## Configurar Groq

1. Obtén una credencial de Groq con acceso a modelos de conversación. [Consola de Groq](https://console.groq.com/keys)
2. En una instalación nueva, ejecuta `Copy-Item .streamlit/secrets.toml.example .streamlit/secrets.toml`. Si ya tienes ese archivo, edita la entrada existente.
3. Asigna la credencial a `GROQ_API_KEY` en el archivo local y reinicia Streamlit. El archivo con la clave está excluido de Git.
4. Genera una predicción y pulsa **Generar recomendaciones**. Se envían el recinto, el periodo, el pronóstico y su contexto histórico. Las acciones cubren personal, programación cultural y accesibilidad.

La integración consulta los modelos activos y comprueba su compatibilidad al solicitar la respuesta. Un fallo conserva los resultados locales. Las pruebas de Groq usan transporte simulado. Queda pendiente la verificación con una credencial real. [Modelos](https://console.groq.com/docs/models) · [API](https://console.groq.com/docs/api-reference)

## Reproducir y probar

```powershell
.\.venv\Scripts\python.exe -m atlas.build
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

El primer comando lee el CSV original y regenera los tres archivos de `artifacts/`. El segundo contrasta conteos con el CSV, comprueba los cortes temporales, reentrena y compara las métricas, verifica las probabilidades y ejercita las cuatro pantallas y las respuestas simuladas de Groq.

En la entrega local pasaron las 20 pruebas automatizadas. También se recorrieron las cuatro pantallas con el servidor de Streamlit y con Chromium a 320 píxeles de ancho. Se verificó el resultado de una predicción, la ausencia de navegación lateral y que el contenido no excediera el ancho de la ventana.

## Estructura

| Ruta | Contenido |
|---|---|
| `app.py` | Inicio de Streamlit y delegación de la navegación. |
| `atlas/` | Configuración, acceso y validación del CSV, transformación, clasificación, entrenamiento, evaluación, persistencia, predicción, estadísticas e integración con Groq. |
| `ui/` | Navegación, cuatro pantallas, recursos compartidos y presentación de gráficos. |
| `artifacts/` | Tabla mensual, modelo entrenado con sus umbrales e informe con cobertura, métricas, versiones y huellas SHA-256. |
| `tests/` | Pruebas de datos, modelo, servicios de Groq y Streamlit. |
| `docs/` | Arquitectura por módulo, tratamiento de datos y evaluación del modelo. |
| `.streamlit/` | Configuración de la aplicación y ejemplo de secretos. |
| `data/raw/f68304f4-844b-41c0-bde5-cf22a4b2e4c1.csv` | Datos oficiales del INAH utilizados en el entrenamiento. |

La carpeta local también contiene la consigna académica suministrada. La ejecución de la aplicación depende únicamente del código y de los artefactos del proyecto. [Responsabilidad de cada módulo](docs/arquitectura.md)

## Despliegue posterior en Streamlit Community Cloud

1. Cuando corresponda publicar, incluye en el repositorio el código, el CSV original, `artifacts/`, `requirements.txt` y la configuración de ejemplo. Revisa que el secreto local y `.venv/` queden excluidos.
2. En Community Cloud crea una aplicación desde ese repositorio, elige la rama correspondiente e indica `app.py` como archivo principal.
3. En la configuración avanzada selecciona Python 3.14 y, para habilitar recomendaciones, añade `GROQ_API_KEY` en **Secrets** con el formato del ejemplo.
4. Tras desplegar, verifica la navegación, un mes histórico sin datos y una predicción con y sin recomendaciones. Si hay incompatibilidad de versiones con el PKL, instala las versiones fijadas o regenera los artefactos en un entorno compatible y revísalos antes de actualizar el repositorio.

La publicación y el despliegue quedan para la siguiente etapa. [Guía oficial de Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

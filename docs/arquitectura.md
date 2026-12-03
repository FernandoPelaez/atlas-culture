# Arquitectura

La aplicación ejecuta dos flujos. En el primero, `python -m atlas.build` convierte la fuente oficial en una tabla mensual, entrena con ella y guarda el modelo y la evaluación. En el segundo, Streamlit consulta esos artefactos y delega en los servicios las operaciones del usuario. El backend se puede importar desde Python y probar sin iniciar un servidor.

## Responsabilidades

| Módulo | Responsabilidad |
|---|---|
| `atlas/config.py` | Define rutas fijas, meses, clases, semilla, cortes y mínimo de historia. |
| `atlas/source.py` | Lee el CSV como texto, valida esquema, identidades, años y conteos. Distingue duplicados idénticos de conflictos. |
| `atlas/processing.py` | Resuelve identidades, pasa de ancho anual a largo mensual, reconcilia el solapamiento de Morelos y genera el resumen de calidad. |
| `atlas/labels.py` | Ajusta los dos terciles por recinto y aplica las reglas de clase con límites inclusivos. |
| `atlas/features.py` | Construye las entradas disponibles al corte, con la misma función en entrenamiento e inferencia. |
| `atlas/training.py` | Forma pronósticos históricos, separa periodos, ajusta los dos pipelines y selecciona por validación. Construye las referencias de comparación. |
| `atlas/evaluation.py` | Calcula exactitud, F1 macro, métricas por clase y matriz con orden explícito. |
| `atlas/artifacts.py` | Escribe los archivos por reemplazo, publica el informe al final, comprueba versiones y verifica los bytes antes de cargar. |
| `atlas/build.py` | Coordina la regeneración desde el CSV y registra su huella de origen. |
| `atlas/statistics.py` | Construye el catálogo de recintos, aplica filtros y calcula cobertura, totales, medianas y series. |
| `atlas/prediction.py` | Identifica recintos y fechas elegibles, valida las entradas y devuelve probabilidades, clase, umbrales y contexto histórico. |
| `atlas/groq.py` | Descubre modelos, construye la solicitud, valida la respuesta y traduce fallos del proveedor a mensajes seguros. |
| `app.py` y `ui/navigation.py` | Configuran la página y dirigen el selector principal a la pantalla elegida. |
| `ui/home.py` | Presenta el propósito de Atlas Culture y las consultas disponibles. |
| `ui/dashboard.py` | Presenta los indicadores y la evolución mensual por año. |
| `ui/predictions.py` | Recoge la selección, presenta el resultado de esa consulta y permite solicitar recomendaciones. |
| `ui/historical.py` | Presenta filtros y detalle mensual desglosado. |
| `ui/resources.py` | Mantiene la caché de la tabla y del modelo y obtiene la credencial de `st.secrets`. |
| `ui/charts.py` | Presenta series Plotly adaptables y formatea cifras y ausencias. |
| `tests/test_data.py` | Reconcilia los totales originales y comprueba validación, identidades, solapamientos, duplicados, faltantes y filtros. |
| `tests/test_model.py` | Verifica los límites, los cortes, la independencia del futuro, el reentrenamiento y la correspondencia entre clases y probabilidades. |
| `tests/test_groq.py` | Recorre el contrato HTTP con modelos simulados, errores del proveedor y contenido inválido. |
| `tests/test_streamlit.py` | Recorre las pantallas y comprueba los cambios de selección, los resultados y el manejo de Groq. |

## Contratos y operación

`process(read_source())` devuelve una tabla mensual y un resumen de calidad. `train(data)` devuelve el pipeline elegido, sus umbrales y el informe. `Forecaster.predict(estado, museo_id, mes, año)` devuelve un objeto `Prediction` con los datos que comparte la pantalla con Groq. Las estadísticas aceptan el mismo esquema mensual que consume la predicción.

La selección de un recinto utiliza su identificador interno. El nombre visible puede cambiar por año. La sesión conserva una predicción asociada al conjunto exacto de filtros y a la versión de los artefactos. Las recomendaciones se generan a petición del usuario y quedan vinculadas a ese resultado.

El único PKL que abre la aplicación es `artifacts/modelo.pkl`. Su huella debe coincidir con el informe del mismo proyecto. La comprobación detecta corrupción y mezclas de versiones. La confianza en el modelo y en el manifiesto procede del repositorio revisado o del entrenamiento local. Regenera los artefactos en una sola ejecución y distribúyelos juntos.

El cliente de Groq consulta `GET /models`, descarta entradas inactivas y familias conocidas de audio y moderación. Prioriza modelos de conversación conocidos y admite identificadores nuevos del catálogo. Confirma la compatibilidad al solicitar chat con salida JSON y prueba hasta tres modelos ante incompatibilidad del endpoint. Usa plazos de cuatro segundos para la conexión y doce segundos para operaciones de red. Solo acepta una respuesta JSON terminada con tres acciones de texto. Descarta números explícitos y enlaces en las acciones para reducir el riesgo de presentar cifras inventadas. El equipo del museo juzga la viabilidad de las propuestas.

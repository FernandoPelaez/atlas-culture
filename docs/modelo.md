# Evaluación de afluencia cultural

La regresión logística acertó **1.465 de 2.424** clasificaciones en la prueba, un **60,44 %**. El F1 macro fue **0,5451**. El resultado queda por debajo de la meta académica del 80 % y de la referencia estacional en esta misma prueba. [Informe reproducible](../artifacts/evaluacion.json)

## Qué aprende el modelo

La unidad de predicción es un museo en un mes. Para cada recinto se calculan los terciles de sus totales completos disponibles hasta septiembre de 2022. Los visitantes nacionales y extranjeros tienen el mismo peso. Este criterio define la demanda en relación con el volumen propio del recinto.

| Clase | Regla para el total mensual |
|---|---|
| Baja | Menor o igual al primer tercil. |
| Media | Mayor al primer tercil y menor o igual al segundo. |
| Alta | Mayor al segundo tercil. |

Se requieren al menos 24 observaciones y dos umbrales distintos. Los empates respetan la misma regla en todos los periodos, por lo que las clases pueden tener tamaños diferentes. Para emitir un pronóstico se exige además al menos un total observado en los doce meses anteriores al corte. Las series sin umbrales o sin actividad de reporte reciente permanecen disponibles para consulta histórica. Un mes con cero visitantes cuenta como observación.

## Entradas y horizonte

El pipeline recibe **16 variables**. Las primeras cuatro corresponden al estado, el identificador del museo, el año y el mes. Se añaden el horizonte en meses, el seno y coseno del mes, y el número de meses completos en el último año. Se calculan cinco medidas de visitas anteriores al pronóstico o disponibles al cierre del mes de corte:

- Mediana histórica, mediana de los últimos doce meses y mediana de los últimos tres meses.
- Total del mismo mes del año anterior.
- Mediana del mismo mes calendario en los últimos cinco años.

Las tres entradas restantes comparan las medianas anual, trimestral y estacional con la mediana histórica mediante diferencias de `log(1 + visitas)`. Así se pueden comparar cambios relativos entre museos de tamaños distintos, incluidos recintos con mediana cero.

El retrospectivo reproduce una decisión anual tomada al cierre de septiembre. En cada ciclo se pronostican octubre a septiembre con el historial disponible en ese corte. Un dato de enero del ciclo nunca entra en las variables de febrero del mismo ciclo. En el siguiente corte, los registros ya observados pueden formar parte del historial. El CSV no contiene fechas de publicación ni versiones históricas, por lo que se supone que el dato del mes de corte ya estaba disponible.

## Separación cronológica

| Uso | Periodo de objetivos evaluables | Meses-recinto observados | Evaluables | Recintos |
|---|---|---:|---:|---:|
| Entrenamiento | Oct. 1996 – sep. 2022 | 32.097 | 30.966 | 104 |
| Validación | Oct. 2022 – sep. 2024 | 2.433 | 2.424 | 101 |
| Prueba | Oct. 2024 – sep. 2026 | 2.508 | 2.424 | 101 |

El conteo observado de entrenamiento incluye enero a septiembre de 1996. Esos meses iniciales aportan historia al primer pronóstico de octubre. La cobertura de prueba es 2.424 / 2.508, un 96,65 %. Los umbrales y los preprocesadores se ajustan con entrenamiento. El PKL conserva el pipeline evaluado. Las decisiones de elegibilidad se aplican también en producción.

## Selección por validación

| Método | Exactitud | F1 macro |
|---|---:|---:|
| Regresión logística multinomial | 59,53 % | 0,5257 |
| Gradient boosting por histogramas | 60,48 % | 0,5200 |
| Referencia estacional | 62,71 % | 0,5636 |
| Clase más frecuente del entrenamiento | 19,10 % | 0,1069 |

Se compararon dos clasificadores probabilísticos. El criterio de selección fue el mayor F1 macro en validación, con exactitud como desempate, para dar el mismo peso a las tres clases. La regresión logística obtuvo el mejor resultado entre ambos. Su pipeline codifica categorías con one-hot, imputa los predictores históricos faltantes con medianas de entrenamiento y estandariza las variables numéricas. El competidor usa categorías codificadas, tratamiento nativo de faltantes, regularización y una profundidad de árbol limitada por el número de hojas.

Las dos referencias permiten valorar la utilidad del aprendizaje. La estacional clasifica el conteo del mismo mes del año anterior con los umbrales del entrenamiento. Si falta ese conteo, usa la mediana histórica disponible al corte. Esta regla obtuvo **70,63 % de exactitud y 0,6863 de F1 macro en prueba**, por encima del clasificador. El clasificador entrega las tres probabilidades con `predict_proba()`. Estas estimaciones no cuentan con una validación de calibración independiente.

## Prueba reservada

| Clase | Precisión | Recall | F1 | Casos |
|---|---:|---:|---:|---:|
| Baja | 0,6697 | 0,8051 | 0,7312 | 1.206 |
| Media | 0,5512 | 0,2358 | 0,3303 | 776 |
| Alta | 0,4844 | 0,7036 | 0,5738 | 442 |
| Macro | 0,5684 | 0,5815 | 0,5451 | 2.424 |

Las filas de la matriz corresponden al nivel observado y las columnas al estimado.

| Observado / estimado | Baja | Media | Alta |
|---|---:|---:|---:|
| Baja | 971 | 106 | 129 |
| Media | 391 | 183 | 202 |
| Alta | 88 | 43 | 311 |

De 776 meses con afluencia media, el modelo identificó 183. Para planificar turnos alrededor de esa categoría conviene consultar el comportamiento estacional del museo y las probabilidades completas. El 80 % no se alcanza con los modelos evaluados.

## Límites y mejoras evaluables

El CSV registra visitas y calendario. Carece de aforo, exposición programada, calendario de cierres y dotación de personal. Las variaciones de visitas pueden tener múltiples causas. Los niveles relativos de afluencia no miden saturación, seguridad ni el número de empleados necesarios.

Una próxima evaluación puede incorporar calendarios de apertura y eventos conocidos al emitir el pronóstico, contrastar una regla estacional calibrada para producir probabilidades y evaluar horizontes cortos por separado. Para comparar mejoras, conviene fijar las reglas de antemano, validar con varios cortes temporales y reservar meses nuevos para la prueba final.

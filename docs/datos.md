# Datos y transformación

El INAH publica visitas mensuales de nacionales y extranjeros a museos abiertos al público. Este proyecto trabaja con la copia entregada, en UTF-8, identificada por el recurso `f68304f4-844b-41c0-bde5-cf22a4b2e4c1`. El portal identifica el conjunto con licencia CC BY 4.0 y advierte que el histórico puede recibir revisiones. [Ficha del INAH en datos.gob.mx](https://www.datos.gob.mx/dataset/visitantes_museos_abiertos_publico)

## Inventario de la copia

| Medida | Resultado |
|---|---:|
| Filas anuales × columnas | 3.114 × 29 |
| Periodo con conteos | Enero de 1996 a septiembre de 2026 |
| Estados y recintos históricos | 31 y 110 |
| Nombres originales de recinto distintos | 132 |
| Duplicados exactos | 0 |
| Claves SIINAH ausentes recuperadas | 3 |
| Filas mensuales después de reconciliar Morelos | 37.356 |
| Registros museo-mes con ambos conteos | 37.038 |
| Registros museo-mes sin total | 318 |
| Registros completos cuyo total es cero | 4.618 |
| Visitas nacionales | 220.687.366 |
| Visitas extranjeras | 23.336.654 |
| Visitas totales | 244.024.020 |

La huella SHA-256 del original es `7f29b662dbfa903f4a2f7441cbceaeab1bc7d25792cad85185269ddf27768c39`. Las pruebas reconcilian ambas sumas parciales con las 24 columnas mensuales de la fuente.

## Lectura e identidad

- Cada fila tiene `_id`, `anio`, `estado`, `clave_siinah`, `recinto` y doce pares `<mes>_nac` y `<mes>_ext`. Las claves se leen como texto para conservar ceros iniciales. Los conteos admiten enteros no negativos y celdas vacías.
- Se normalizan Unicode, espacios y comillas de control en nombres. El identificador interno combina estado normalizado y clave SIINAH. Así se distinguen las claves 4100015, 4100016 y 4100017 compartidas entre estados.
- En Hidalgo, la clave 2402000 registra el Museo de la Fotografía y el Museo Regional de Hidalgo, incluso en un mismo año. El identificador incorpora además el nombre normalizado para mantener las dos series.
- Las tres claves en blanco pertenecen al Museo de la Costa Oriental y al Gran Museo de Chichén Itzá. Se recupera la clave únicamente cuando el mismo nombre normalizado en el mismo estado presenta una sola clave conocida. Esta reconciliación usa identidad de catálogo. Los conteos de visitantes no intervienen.
- En Morelos, el recinto 2301000 aparece dos veces en 2024. La fila de Cuauhnáhuac registra visitas en enero y febrero. La de los Pueblos de Morelos registra visitas de marzo a diciembre. Se selecciona el par mensual con actividad y se conserva un solo par cuando ambos son cero. Si se solapan conteos positivos o falta un componente, se interrumpe el procesamiento para revisar la fuente.
- El catálogo presenta el nombre más reciente. El registro mensual conserva el nombre de la fila de origen. Un conflicto nuevo de museo, año y mes requiere revisión. El procesamiento elimina filas idénticas y rechaza identificadores de fila con contenido contradictorio.

## Periodos y ausencias

Se desdobla cada fila anual en doce posiciones mensuales. El CSV contiene ambos componentes para los meses observados. Los 106 recintos de 2026 tienen vacíos ambos conteos de octubre a diciembre, lo que explica los 318 totales ausentes. Se conserva cualquier cero explícito. Un cero por sí solo no permite determinar si hubo cierre o si el museo abrió sin recibir visitas.

El total requiere ambos componentes. Si en otra copia faltara solo uno, la tabla mantendría el componente conocido y el total quedaría ausente. El entrenamiento omite objetivos sin total. Los gráficos dejan un hueco cuando todo el periodo carece de observaciones. Las sumas agregadas reflejan los totales disponibles y los indicadores informan la cobertura.

Los años sin fila anual para un recinto carecen de registro. El proceso no crea filas anuales, rellena visitas ni proyecta los meses faltantes para completar un total anual. Al comparar años, considera que 2026 es parcial y que el número de recintos puede cambiar.

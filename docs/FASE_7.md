# Fase 7 · Rendimiento del motor SQL

## Resultado y decisión

La suite completa del backend pasó en `db_test`: 97 pruebas aprobadas en 3,84 s. La única advertencia correspondió al uso de `httpx` con el cliente de pruebas de Starlette.

Se incorporó el índice B-tree `analytics.ix_match_participants_team_id_side` sobre `(team_id, side)` en la revisión Alembic `4e91ad7c13b2`. La siguiente medición procede de PostgreSQL **17.12**, con el rol `matches_app`, **16 000 partidos**, **32 000 participantes** y **110 932 mediciones**. Cada tiempo es la mediana de cinco ejecuciones con caché caliente.

| Consulta | Antes | Con índice | Reducción del tiempo | Bloques compartidos antes → después |
|---|---:|---:|---:|---:|
| Promedios generales | 7,776 ms | 6,107 ms | 21,5 % | 3850 → 3752 |
| Últimos cinco por condición | 3,365 ms | 1,898 ms | 43,6 % | 1129 → 1031 |
| Historial directo | 2,550 ms | 0,215 ms | 91,6 % | 825 → 217 |

En el historial directo, el plan original recorría los 32 000 participantes y descartaba 31 750 para identificar las 250 apariciones de un equipo. Con el índice, PostgreSQL usó un `Bitmap Index Scan` para cada equipo y obtuvo los mismos tres cruces. En los últimos cinco por condición, consultó 125 entradas de índice por equipo antes de resolver la ventana. En los promedios generales todavía necesita agregar las observaciones de todos los partidos seleccionados, lo que ayuda a interpretar su menor reducción de tiempo.

El índice ocupó **248 KiB** (253 952 bytes) y aparece en **15 de 15 planes** posteriores. Los tres casos devolvieron filas idénticas en el mismo orden, incluidos ceros y valores ausentes. Todos los planes registraron cero bloques compartidos leídos y accesos a bloques ya en caché. La mejora medida corresponde a esta distribución y a estas consultas.

En la medición original el índice se llamó `ix_bench_participants_team_side`. La migración conserva la tabla, el orden de columnas y el método de acceso medidos. Las nuevas ejecuciones del benchmark aplican la propia migración después de medir la revisión base.

El [extracto de la ejecución de 16 000 partidos](benchmark/fase-7-16k.json) contiene los 30 tiempos individuales y, para cada caso y escenario, el plan completo de la ejecución correspondiente a la mediana.

Para aplicar la revisión en desarrollo desde la raíz:

```powershell
docker compose --profile migration run --rm migrate
```

## Ejecutar el experimento

Desde la raíz del repositorio, con Docker Desktop en ejecución:

```powershell
docker compose --profile benchmark run --rm --build benchmark
```

La consola presenta la mediana del tiempo de ejecución en milisegundos y los bloques compartidos consultados antes y después para tres consultas. El informe completo se guarda en `backups/benchmark/fase-7.json`. Para consultar los resultados en PowerShell:

```powershell
$medicion = Get-Content -Raw backups/benchmark/fase-7.json | ConvertFrom-Json
$medicion.filas_por_tabla
$medicion.antes.ultimos_5_por_condicion.planes[0].Plan | ConvertTo-Json -Depth 40
$medicion.despues.ultimos_5_por_condicion.planes[0].Plan | ConvertTo-Json -Depth 40
```

Para contrastar la misma hipótesis con un volumen mayor y conservar ambos informes:

```powershell
docker compose --profile benchmark run --rm benchmark python -m scripts.benchmark_analytics --matches-per-space 16000 --repetitions 7 --output /results/fase-7-32k.json
```

Al terminar puedes detener exclusivamente el servidor del experimento con `docker compose --profile benchmark stop db_bench`.

## Datos y aislamiento

El perfil arranca un PostgreSQL 17 dedicado, `db_bench`, sin publicar puertos ni montar el volumen de desarrollo. Usa el mismo inicializador de roles del proyecto. La ejecución predeterminada genera **16 000 partidos y 32 000 participantes**, repartidos en dos espacios de 64 equipos. El espacio Personal sembrado por la migración queda vacío. El calendario cambia los rivales entre rondas, alterna las condiciones de los equipos y contiene varias fechas empatadas. Hay goles, tiros, córners y posesión, con combinaciones deterministas de ceros conocidos y mediciones omitidas.

El script aplica la revisión de partida `1d2ac44e719f`, crea el calendario y ejecuta los triggers diferidos antes del experimento. Datos, tablas e índice se crean dentro de una transacción de PostgreSQL que se revierte al cerrar la conexión. El informe se escribe en el host. Se utiliza un bloqueo de transacción para serializar ejecuciones simultáneas sobre el mismo servidor de laboratorio.

## Hipótesis y método

Las claves existentes de participantes comienzan por `match_id`. Sirven para recuperar los dos lados de un encuentro. En la pantalla de comparación, el punto de partida son los equipos seleccionados. Se ensaya **un solo índice B-tree sobre `analytics.match_participants (team_id, side)`** para aislar su efecto. El identificador de equipo ya es global y las consultas conservan el filtro de espacio.

| Caso de la API | Parámetros del experimento |
|---|---|
| Promedios generales | Primer y segundo equipo, todas las localías, historial completo |
| Últimos cinco por condición | Primer equipo como local y segundo como visitante, cinco encuentros por equipo |
| Historial directo | Los mismos dos equipos, ambas localías, orden habitual de fecha e identificador |

1. Actualizar estadísticas del planificador con `ANALYZE`. Ejecutar las consultas parametrizadas de `app/services/analytics.py` bajo el rol `matches_app`.
2. Calentar cada caso con una ejecución ordinaria y guardar las filas ordenadas. Ejecutar cinco veces `EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON)`. La mediana usa el tiempo total de ejecución del servidor.
3. Crear el índice candidato bajo el rol de migraciones. Repetir los mismos parámetros, rol de consulta, calentamiento y número de mediciones en la misma conexión.
4. Comparar las filas completas de ambas ejecuciones. Una diferencia impide publicar el informe. El JSON conserva la versión del servidor, los parámetros, el volumen real por tabla, el tamaño del índice, las huellas de resultados y todos los planes.

## Interpretación y decisión

Para cada caso, compara `Execution Time` y los bloques del nodo raíz. Localiza el nombre del índice en los planes posteriores y revisa en qué tabla cambió el acceso. Los contadores de bloques incluyen visitas repetidas. Una lectura de bloque puede satisfacerse desde la caché del sistema operativo. La prueba mide consultas calentadas sobre datos sintéticos y un solo cliente. La latencia HTTP, la concurrencia y el coste de mantener el índice en escrituras quedan fuera de esta medición. [Documentación de EXPLAIN en PostgreSQL 17](https://www.postgresql.org/docs/17/sql-explain.html)

En volúmenes o distribuciones diferentes, vuelve a ejecutar los tres casos y compara sus planes con la medición registrada arriba.

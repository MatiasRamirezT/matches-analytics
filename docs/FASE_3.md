# Fase 3 · Registro de partidos

## Recorrido funcional

En Partidos, elige un espacio con al menos dos equipos y una competición. Selecciona la fecha, la competición, los equipos y sus goles. El panel de estadísticas se genera a partir del catálogo de PostgreSQL. Cero registra una medición; dejar el campo vacío conserva el dato como desconocido. El historial muestra los partidos por fecha descendente y usa el identificador para desempatar. Permite consultar las métricas de ambos equipos, editar el encuentro y confirmar su borrado.

## Contrato de la API

| Método | Ruta bajo `/api/v1` | Resultado |
|---|---|---|
| GET | `/stat-types` | Catálogo, unidades, tipo, límites y estado de cada métrica |
| GET / POST | `/matches?workspace_id=N` | Historial del espacio o alta completa con respuesta 201 |
| GET / PUT / DELETE | `/matches/{id}?workspace_id=N` | Detalle, sustitución completa o borrado con respuesta 204 |

El alta y la edición reciben `played_on`, `competition_id`, `home` y `away`. Cada participante incluye `team_id`, `goals` y, opcionalmente, `statistics`, un objeto cuyas claves son códigos del catálogo. Por ejemplo, `{"corners": "0", "possession": "42.75"}` registra cero córners y 42,75 % de posesión. Los decimales viajan como cadenas desde el formulario. La respuesta incluye nombres de equipos y competición y una marca `updated_at`.

## Decisiones técnicas

- El alta y la edición escriben cabecera, participantes y valores con un único commit. Los flush intermedios ordenan las escrituras y permiten intercambiar local y visitante respetando la unicidad de equipo por partido. PostgreSQL verifica los triggers diferidos al confirmar.
- Las escrituras comprueban el espacio y la pertenencia de las referencias. Una edición o un borrado bloquea la fila del encuentro. La interfaz envía `expected_updated_at`; si otra sesión modificó el partido, la API responde 409. El usuario puede volver a abrir la versión actual desde el historial.
- La API valida tipos, precisión y límites antes de escribir en `NUMERIC(12,2)`. Si están presentes ambas métricas, los tiros a puerta no pueden superar los totales del mismo participante. En una edición, omitir una métrica activa retira ese valor. Las métricas inactivas se conservan al mantener al equipo en el mismo lado y siguen visibles en el detalle. Sustituir a un participante retira sus datos anteriores.
- Las lecturas unen partido, competición y participantes y usan una unión externa con los valores estadísticos. Un equipo sin métricas sigue apareciendo con su marcador. Se reutilizan las tablas y la migración de la Fase 0.

## Comprobaciones

```powershell
docker compose --profile test run --rm tests
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run lint
```

La suite backend contiene 73 casos. Los nuevos casos cubren validación, aislamiento por espacio, ciclo HTTP, conflictos de versión y rollback. La prueba de rollback adelanta las restricciones diferidas solo en su transacción de prueba y verifica que un fallo posterior a la escritura de la cabecera conserva la fecha, los participantes y las estadísticas originales.

Para la aceptación visual, registra un partido con cero córners locales y deja vacíos los visitantes. Recarga la pantalla, abre las estadísticas y comprueba que distingue cero de «Sin dato». Edita el marcador y verifica el cambio. Para comprobar conflictos, abre el mismo encuentro en dos pestañas, guarda una edición y prueba a guardar la versión anterior desde la otra. Finaliza borrando únicamente el partido de prueba.

La fase siguiente corresponde al motor estadístico SQL y sus consultas de promedios, últimos N y enfrentamientos directos.

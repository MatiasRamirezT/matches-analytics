# Matches Analytics · Estado del proyecto

## Fase 7 · Experimento de rendimiento

Matias ejecutó el benchmark con dos ligas y 16 000 partidos en PostgreSQL 17.12. Se revisaron los 30 planes del informe. El índice por equipo y condición redujo la mediana del historial directo de 2,550 a 0,215 ms. Las tres consultas conservaron sus resultados. La revisión Alembic `4e91ad7c13b2` incorpora el índice y el perfil Compose `benchmark` permite repetir el experimento en una base aislada. La fase siguiente es la 8, despliegue y prueba de respaldo y restauración.

[Ejecutar e interpretar el benchmark de la Fase 7](FASE_7.md)

La ejecución final de Matias en `db_test` aprobó las 97 pruebas del backend en 3,84 s. Pytest informó una advertencia de deprecación de Starlette por el uso de `httpx` con `TestClient`. Con este resultado queda resuelta también la verificación de PostgreSQL pendiente desde la Fase 4.

## Fase 6 · Visualización de datos

Al elegir dos equipos aparecen tres gráficos de Recharts. Los datos proceden de las dos consultas de comparación e historial de la Fase 4. El navegador carga el código de gráficos cuando hay resultados. Las tablas conservan los valores individuales y el tamaño de muestra de cada promedio.

| Gráfico | Qué representa | Cómo leerlo |
|---|---|---|
| Barras | Una métrica del catálogo, incluidas las personalizadas | Usa la unidad original y los filtros de condición y últimos N. Los porcentajes tienen una escala de 0 a 100. El texto inferior distingue un cero registrado de una medición ausente. |
| Radar | Hasta seis métricas con datos en ambos equipos | Cada eje usa el mayor promedio de la pareja como referencia de 100. Dos ceros quedan en el centro. El radar requiere tres ejes comparables. Un valor mayor en goles en contra significa más goles recibidos. |
| Goles en los últimos cruces | Hasta diez partidos directos, del más antiguo al más reciente | Cada serie representa siempre al mismo equipo aunque cambie de localía. Las fechas empatadas conservan el orden por identificador. El historial completo sigue debajo. |

Las pruebas del frontend pasaron de 15 a 17. Cubren el cambio de gráfico y métrica, la selección al cambiar filtros, el tratamiento de ceros y datos ausentes y el orden de los cruces. Pasaron también la compilación de producción y ESLint. En Edge se comprobó la selección de equipos y métrica, el cambio de barras a radar y la presencia de las series de goles con datos de prueba. A 390 y 1180 píxeles, los gráficos cabían en la página y las etiquetas del radar quedaban dentro del área visible.

La suite PostgreSQL sigue pendiente de verificación en Docker. La próxima fase del plan es la 7, con generación de datos en volumen y mediciones de rendimiento mediante `EXPLAIN ANALYZE`.

## Fase 5 · Portada de enfrentamientos

La ruta principal presenta dos tarjetas de selección manual, Local y Visitante. La dirección anterior de Comparaciones redirige a la portada. Cada tarjeta abre el selector de equipos con ratón, teclado o pantalla táctil. Al seleccionar dos equipos distintos se cargan los promedios y los cruces directos. Cambiar o quitar una selección actualiza la vista.

El formulario de propietario tiene una ruta independiente, sin enlace en el menú. Una respuesta 204 de la API abre Equipos con las herramientas de gestión habilitadas. Salir descarta el token de la pestaña, limpia la caché y vuelve a la portada pública.

El frontend pasó sus 15 pruebas, la compilación de producción y ESLint. Se comprobaron la selección vacía inicial, la exclusión del mismo equipo, el cambio de filtros, una clave rechazada, la entrada a edición y la salida. Docker denegó el acceso al motor durante la revisión de esta fase. La siguiente fase del plan corresponde a los gráficos con Recharts.

## Estado al entregar la Fase 4

La Fase 3 está registrada en el commit `f281511`. La Fase 4 incorpora el motor SQL, la consulta pública de un espacio y la edición por el propietario. Pasaron 15 pruebas del frontend y 42 del backend independientes de PostgreSQL. La aceptación de la Fase 4 queda pendiente de ejecutar las 94 pruebas del backend en `db_test`. La selección de equipos y el historial directo de la Fase 5 ya tienen una primera interfaz. Los gráficos, las mediciones de rendimiento y el despliegue corresponden a las fases 6, 7 y 8.

[Operación y pruebas de la Fase 4](FASE_4.md) · [Registro de partidos de la Fase 3](FASE_3.md) · [Catálogos de la Fase 2](FASE_2.md)

## Informe histórico de cierre de la Fase 1

## Resultado y punto de partida

Las fases 0 y 1 están completas. Matias confirmó el funcionamiento del catálogo en su entorno local tras arrancar los servicios con Docker Compose. **La siguiente fase es la 2, gestión de equipos, logos y competiciones.** Quedan siete fases planificadas, de la 2 a la 8.

La Fase 0 entregó la infraestructura Docker, el esquema relacional, las restricciones, los triggers, la separación de roles y las primeras 38 pruebas de PostgreSQL. La Fase 1 conectó esa base con una interfaz navegable. Su recorrido de aceptación fue abrir Inicio y ver el espacio «Personal», creado por la migración inicial y leído a través de la API.

La página Inicio lee los espacios de trabajo de PostgreSQL. El catálogo distingue carga, conexión pausada, error con reintento, lista vacía y datos recibidos. Las páginas Equipos, Competiciones, Partidos y Comparaciones indican la fase de entrega de cada función.

## Recorrido de una consulta

1. `frontend/src/features/workspaces/WorkspaceCatalog.tsx` solicita el catálogo mediante TanStack Query.
2. `frontend/src/api/workspaces.ts` transmite la señal de cancelación y valida la respuesta con Zod.
3. El navegador solicita `/api/v1/workspaces`. En desarrollo, Vite dirige la petición al backend mediante `API_PROXY_TARGET`. Dentro de Compose el destino es `http://backend:8000`. Para usar una API en otro origen se puede establecer `VITE_API_BASE_URL` antes de iniciar Vite o compilar la aplicación.
4. El router de espacios usa la sesión de SQLAlchemy por petición y consulta con el rol `matches_app`. Ordena por nombre e identificador. El modelo y los privilegios provienen de la migración inicial `cc2549feee25`.
5. `GET /api/v1/health` comprueba el proceso. `GET /api/v1/health/database` comprueba PostgreSQL. La API registra la categoría del fallo de conexión sin imprimir consultas ni credenciales. CORS admite por defecto los orígenes locales de Vite en el puerto 5173. El proceso FastAPI admite una lista JSON en `CORS_ORIGINS`.

## Interfaz y alcance funcional

React Router gestiona las rutas y el enlace activo. El menú lateral de escritorio pasa a la cabecera en pantallas estrechas. El tema negro y dorado reproduce los contornos suaves del mockup aprobado. Un control permite cambiar al tema claro y conserva la elección en el navegador. Los estilos respetan la preferencia de movimiento reducido.

El catálogo de Inicio es la primera consulta de negocio disponible en la interfaz. Se eligió una lectura con el rol de aplicación para comprobar toda la conexión antes de introducir escrituras. Los componentes del catálogo y las rutas de navegación están separados, por lo que cada página puede incorporar su propia funcionalidad en la fase correspondiente.

## Archivos principales

| Área | Archivos relativos a la raíz | Función |
|---|---|---|
| Configuración y API | `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/api/{v1,health,workspaces}.py` | Registro de routers, orígenes locales, comprobaciones de salud, contrato del catálogo y respuesta 503 |
| Pruebas backend | `backend/tests/test_api.py`, `backend/tests/test_api_postgres.py` | Comportamiento HTTP, errores, CORS y lectura del catálogo con el rol de aplicación sobre PostgreSQL |
| Navegación y diseño | `frontend/src/{main.tsx,App.tsx,App.css,index.css}`, `frontend/index.html` | Proveedores, rutas, menú, estados visuales y tema persistente |
| Consulta de datos | `frontend/src/features/workspaces/WorkspaceCatalog.tsx`, `frontend/src/api/workspaces.ts` | Consulta cancelable, validación del contrato y representación de los estados del catálogo |
| Integración y pruebas frontend | `frontend/vite.config.ts`, `docker-compose.yml`, `frontend/package.json`, `frontend/src/App.test.tsx` | Proxy hacia la API, integración de Tailwind y pruebas de interfaz |

## Verificación y corrección realizada

| Comprobación | Resultado |
|---|---|
| Backend anterior a este incremento | 45 pruebas aprobadas en Docker según la salida compartida por Matias |
| Backend actualizado | 47 de 47 pruebas aprobadas en Docker en 2,63 s según la salida de Matias, incluida la corrección del registro de la ruta. Starlette emitió una advertencia de deprecación por el uso de `httpx` con `TestClient` |
| Frontend actualizado | 7 pruebas aprobadas en Vitest. TypeScript, Vite y ESLint completados |
| Integración | Matias confirmó el recorrido de aceptación en su entorno local tras la indicación de comprobar Inicio → Catálogo → Personal |

Las **47 pruebas de backend** incluyen las 38 de la Fase 0, ocho casos de API y una prueba del catálogo con PostgreSQL. Las **7 pruebas de frontend** cubren la consulta y sus estados, recuperación tras errores, navegación, persistencia del tema y retorno a Inicio desde una URL desconocida. En conjunto son **54 pruebas automatizadas aprobadas**.

Durante la validación, 46 de las 47 pruebas de backend pasaron al primer intento con la suite ampliada. El caso restante detectó que el registro de un timeout del pool escribía `/workspaces` y omitía el prefijo `/api/v1`. La corrección resuelve la ruta por nombre y la prueba comprueba que el registro excluye los valores de consulta y el diagnóstico interno. La ejecución posterior aprobó las 47 pruebas. La advertencia de Starlette sobre el cliente HTTP de pruebas queda como asunto de mantenimiento.

Al documentar el cierre, la rama local era `main` y su último commit era `d161c8e`, correspondiente a la infraestructura inicial. Los cambios de la Fase 1 seguían en la copia de trabajo, pendientes de commit.

## Cómo repetir la validación

Desde la raíz, con Docker Desktop en ejecución:

```powershell
docker compose --profile test run --rm tests
docker compose up -d --build backend frontend
```

La suite emplea la instancia aislada `db_test`. Para comprobar el recorrido de desarrollo, abrir `http://localhost:5173/` con la migración inicial aplicada y verificar que Inicio muestra el espacio sembrado «Personal». Desde la misma dirección, verificar que Equipos abre su propia ruta y que la selección de tema persiste tras recargar.

## Plan al cierre de la Fase 1

| Fase | Entrega prevista | Cómo reconocer su cierre |
|---|---|---|
| **2 · Equipos y competiciones** | Crear, consultar, editar y eliminar equipos y competiciones por espacio de trabajo. Cargar logos, validar tipo y tamaño y guardar su ruta. | Las operaciones funcionan desde la interfaz y la API. Las pruebas cubren nombres duplicados en un mismo espacio, logos inválidos y restricciones al borrar entidades con historial. |
| **3 · Registro de partidos** | Registrar y editar fecha, competición, local, visitante, goles y estadísticas opcionales. | Un partido se guarda en una sola transacción. Un fallo revierte el conjunto y las pruebas distinguen el cero conocido del dato ausente. |
| **4 · Motor estadístico SQL** | Calcular promedios, últimos N partidos e historial directo entre equipos. | Las consultas reproducen resultados conocidos. Primero se filtra por condición local o visitante y después se toman los últimos N. |
| **5 · Enfrentamientos** | Comparar dos equipos en condición local, visitante o general y consultar sus enfrentamientos directos. | Cada promedio permite identificar los equipos, la condición y el tamaño de la muestra. |
| **6 · Visualización** | Incorporar gráficos con Recharts y adaptar la lectura a escritorio y móvil. | Los gráficos reflejan los valores del motor SQL y se verifican la interacción y la legibilidad. |
| **7 · Rendimiento** | Generar datos en volumen y evaluar consultas e índices con `EXPLAIN ANALYZE`. | Existe una medición reproducible de antes y después que justifica las optimizaciones. |
| **8 · Producción** | Desplegar la aplicación, gestionar secretos y preparar respaldo y restauración de PostgreSQL. | Se verifica el despliegue y se recupera una copia de respaldo en una prueba de restauración. |

El primer incremento propuesto para la Fase 2 es **crear y listar equipos dentro de un espacio de trabajo**. Permite validar una escritura completa desde React hasta PostgreSQL y comprobar que la API traduce la restricción de nombre duplicado en un mensaje comprensible. Después se incorporan edición, eliminación, logos y competiciones.

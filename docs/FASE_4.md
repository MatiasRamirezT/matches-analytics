# Fase 4 · Estadísticas y acceso público

## Qué puede hacer cada persona

| Operación | Visitante | Propietario con clave |
|---|---|---|
| Ver equipos, escudos, competiciones, partidos y sus estadísticas | En el espacio publicado | En cualquiera de sus espacios |
| Elegir dos equipos, cambiar filtros y consultar los cruces | Sí | Sí |
| Crear equipos, cambiar escudos y gestionar competiciones | | Sí |
| Registrar, corregir y borrar partidos con sus estadísticas | | Sí |
| Añadir una métrica al catálogo global | | Sí, desde Partidos |

`PUBLIC_WORKSPACE_ID` selecciona el espacio visible en la web. El valor inicial es `1`. Comprueba el identificador de tu espacio antes de publicar. Los demás espacios requieren la clave incluso al consultar una ruta de la API directamente. Los nombres y las definiciones de las métricas son globales. Los valores registrados en partidos pertenecen al espacio del encuentro.

## Arranque local

Desde la raíz del repositorio, con Docker Desktop en ejecución, comprueba primero la suite en la base aislada.

```powershell
docker compose --profile test run --rm tests
```

Para activar la edición, genera una clave y cópiala al portapapeles.

```powershell
.\backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))" | Set-Clipboard
```

En el archivo local `.env`, pega el valor después de `OWNER_TOKEN=` y configura `PUBLIC_WORKSPACE_ID=1` si ese es el espacio que quieres mostrar. Guarda la clave en tu gestor de contraseñas. Dejar `OWNER_TOKEN` vacío activa la consulta pública con todas las escrituras bloqueadas.

```powershell
docker compose --profile migration run --rm migrate
docker compose up -d --build backend frontend
```

Desde la Fase 5, introduce la clave en la dirección de acceso del propietario para abrir las herramientas de edición. En **Partidos → Añadir métrica al catálogo global** puedes registrar, por ejemplo, un conteo de pases clave. Al guardar la definición aparece una nueva entrada opcional por equipo en el formulario del partido. El límite de las métricas porcentuales es 100. Puedes corregir los valores desde **Partidos → Editar**.

La clave permanece en memoria durante la sesión de la pestaña. Salir de edición limpia la caché de consultas y vuelve a cargar los datos públicos. Recargar la página también cierra la edición. Para sustituir la clave, actualiza la variable del servidor y recrea el servicio backend.

## Cómo leer la comparativa

Selecciona los equipos A y B. La vista inicial usa A como local y B como visitante. Puedes elegir General, Local o Visitante para cada uno. El filtro de últimos partidos se aplica por equipo después de la condición. Si A disputó ayer un encuentro como visitante, al pedir su último partido como local aparecerá el encuentro local más reciente.

Cada promedio incluye el número de partidos con una medición de esa métrica. Si A anotó 0 y 8 córners y dejó un partido sin registrar, la aplicación muestra 4 córners en 2 partidos. Una muestra de 1 a 4 partidos aparece como «muy pequeña» y de 5 a 9 como «limitada». Son avisos descriptivos.

Las coincidencias cuentan, para cada equipo, los partidos de su muestra que cumplen la línea. Los córners del equipo tienen una línea de más de 4,5. Los córners totales del partido suman local y visitante y tienen seis líneas: más de 7,5, 8,5 y 9,5 y menos de 9,5, 10,5 y 11,5. En estas seis líneas solo entran partidos con ambos valores registrados, incluidos los ceros.

Los tiros totales y los goles a favor y en contra se muestran en los promedios. Las otras líneas por equipo usan más de 9,5 en faltas, 3,5 en tiros a puerta, 1,5 en amarillas, 50 % en porcentajes y 0,5 para los demás conteos. El historial directo recoge todos los cruces entre los equipos seleccionados en ambas localías. El marcador presenta primero al local real.

## Implementación

- La revisión Alembic `1d2ac44e719f` añade la vista `analytics.team_match_history`. Cada partido aporta una fila por equipo con rival, condición y goles a favor y en contra. La revisión concede a `matches_app` lectura de la vista y alta de las columnas necesarias del catálogo de métricas. Las definiciones históricas conservan su código y sus reglas.
- Las consultas SQL parametrizadas viven en `backend/app/services/analytics.py`. Una ventana por equipo ordena por fecha e identificador descendentes. Los goles y las mediciones opcionales se agregan por separado para que registrar más métricas en un partido no multiplique su peso en el promedio.
- La política de acceso está en `backend/app/core/access.py`. FastAPI verifica la clave en cada escritura antes de procesar el cuerpo de la petición. Las consultas por espacio comprueban su visibilidad. Las respuestas autenticadas indican `private, no-store`.
- La comparativa en React está en `frontend/src/features/analytics/ComparisonPage.tsx`. Los filtros forman parte de la clave de caché. El acceso del propietario y los formularios de edición comparten la misma API que la interfaz pública.

| Ruta bajo `/api/v1` | Uso |
|---|---|
| `GET /analytics/teams/{id}` | Promedios de un equipo. Acepta `workspace_id`, `side` y `last_n` opcional |
| `GET /analytics/comparison` | Dos equipos distintos con `workspace_id`, `first`, `second`, `first_side`, `second_side` y `last_n` opcional |
| `GET /analytics/head-to-head` | Cruces directos con `workspace_id`, `first` y `second` |
| `POST /owner/session` | Verifica la cabecera `Authorization: Bearer …`. Devuelve 204 si es válida |
| `POST /stat-types` | Alta de métrica por el propietario. Los valores se registran en los partidos |

## Preparación para alojamiento estático

El frontend necesita una API FastAPI accesible por HTTPS, PostgreSQL y almacenamiento persistente para los escudos. En el servidor configura `OWNER_TOKEN`, `PUBLIC_WORKSPACE_ID` y `CORS_ORIGINS` con los orígenes exactos del frontend, por ejemplo `["https://usuario.github.io","https://tu-dominio.example"]`. En el frontend configura únicamente la dirección pública de la API, por ejemplo `VITE_API_BASE_URL=https://api.tu-dominio.example/api/v1`.

Para compilar en PowerShell para una subruta como la de GitHub Pages, desde `frontend`, usa los fragmentos de URL para la navegación y fija la base de los recursos.

```powershell
$env:VITE_HASH_ROUTER = 'true'
npm run build -- --base=/matches-analytics/
```

En un dominio raíz puedes usar `npm run build`. Con el enrutador estándar, configura en el alojamiento la reescritura de rutas de la aplicación hacia `index.html`. El despliegue y la verificación con un dominio real corresponden a la Fase 8.

## Verificación de la fase

El frontend pasó 15 pruebas, compilación TypeScript/Vite y ESLint. Se ejecutaron 42 pruebas del backend independientes de PostgreSQL con peticiones ASGI en memoria. La vista y los cálculos de promedios se comprobaron también con datos conocidos en SQLite. Alembic generó el SQL de la nueva revisión para PostgreSQL. La suite completa reúne 94 pruebas y su ejecución contra PostgreSQL 17 en `db_test` queda pendiente.

Para revisar el comportamiento manualmente, abre la página en una ventana privada, selecciona dos equipos y cambia un filtro. En otra ventana entra como propietario y registra un partido en el espacio público con cero córners en un lado y el campo vacío en el otro. Recarga la ventana privada y revisa los datos y los tamaños de muestra. Al salir de edición deben desaparecer los controles de escritura y los espacios privados.
### Selección de tendencias en el comparador

La API devuelve los conteos de todas las líneas observadas. La tabla destaca las que se cumplieron en al menos la mitad de la muestra de cada equipo, con un mínimo de tres partidos medidos por equipo. Ordena primero por el menor de los dos porcentajes de cumplimiento y después por el mayor. Si ambos porcentajes empatan, prefiere la pareja con mayor muestra mínima y, en último lugar, los córners totales del partido. Muestra todas las líneas que siguen empatadas. Los conteos describen la frecuencia histórica con los filtros activos.

# Fase 8 · PostgreSQL en Supabase y copia local

La web publicada lee y escribe en el esquema privado `analytics` de Supabase mediante FastAPI. Docker conserva la base de desarrollo. Cada copia desde producción crea una base local independiente con fecha UTC. Las escrituras locales posteriores a la importación inicial quedan en desarrollo.

## Primera carga desde el equipo

1. Crea un proyecto Supabase propio. En **Connect**, copia el host del **Session pooler** (puerto 5432), la región y la referencia del proyecto. Comprueba que el servidor sea compatible con los clientes PostgreSQL 17 del contenedor. En Storage crea un bucket **privado** llamado `escudos`. Mantén `analytics` fuera de los esquemas expuestos por la Data API.
2. Conéctate con `psql` al proyecto como administrador. Desde PowerShell en la raíz puedes usar el cliente del contenedor. Sustituye los dos marcadores con los valores de **Connect**.

```powershell
docker compose up -d db
$env:SUPABASE_DB_HOST = '<host del Session pooler>'
docker compose exec -e PGSSLMODE=require db psql -h $env:SUPABASE_DB_HOST -p 5432 -U 'postgres.<referencia>' -d postgres -W
```

En un proyecto nuevo, ejecuta las instrucciones siguientes una vez. Los comandos interactivos de contraseña evitan escribir secretos en el archivo SQL. La concesión temporal de CREATE permite que la restauración cree el esquema. Usa `\q` al terminar para regresar a PowerShell.

```sql
CREATE ROLE matches_app LOGIN;
CREATE ROLE matches_migrator LOGIN;
\password matches_app
\password matches_migrator
GRANT CREATE ON DATABASE postgres TO matches_migrator;
ALTER ROLE matches_migrator IN DATABASE postgres SET search_path TO analytics;
ALTER ROLE matches_app IN DATABASE postgres SET search_path TO analytics;
```

3. Durante la transferencia inicial, pausa la edición de partidos y escudos. Desde PowerShell en la raíz, inicia Docker y exporta. El archivo privado en `backups/` incluye **todos** los espacios de trabajo, estadísticas, secuencias, permisos y versión de Alembic del esquema. Revisa que deseas llevar esos datos al proyecto elegido.

```powershell
docker compose up -d db
python backend/scripts/copia_postgres.py exportar-local
$env:SUPABASE_DB_HOST = '<host del Session pooler>'
$env:SUPABASE_DB_USER = 'matches_migrator.<referencia>'
python backend/scripts/copia_postgres.py importar-supabase backups/<archivo-local>.dump
```

4. La importación requiere un destino sin esquema `analytics`. Crea las tablas y carga los datos en una transacción. Tras el éxito, ejecuta como administrador `REVOKE CREATE ON DATABASE postgres FROM matches_migrator;`. Las próximas migraciones de Alembic deben conectarse con el rol migrador y TLS. El rol de la API es `matches_app`.
5. Los PNG van por separado. Sube los archivos referenciados en `backend/uploads/logos/` a la raíz del bucket conservando los nombres exactos de `analytics.teams.logo_path`. Para el respaldo de escudos, descarga esos objetos a una carpeta privada fechada junto al dump. Haz ambas copias en la misma ventana sin ediciones y comprueba que cada nombre referenciado se abre como PNG.

## Configuración en Vercel

Importa el repositorio como dos proyectos. El proyecto FastAPI usa la raíz `backend` y la entrada `app/main.py`. Configura en el servidor:

| Variable | Valor de producción |
|---|---|
| DB_HOST, DB_PORT, DB_NAME | Host del Session pooler, 5432, postgres |
| DB_USER, DB_PASSWORD | matches_app.<referencia> y contraseña de ese rol |
| DB_SSLMODE | require |
| OWNER_TOKEN, PUBLIC_WORKSPACE_ID | Token privado de propietario y espacio que quieres mostrar |
| CORS_ORIGINS | Lista JSON con el origen HTTPS exacto del frontend |
| LOGO_STORAGE, LOGO_BUCKET | s3, escudos |
| LOGO_S3_ENDPOINT, LOGO_S3_REGION | Endpoint S3 y región indicados por Supabase Storage |
| LOGO_S3_ACCESS_KEY, LOGO_S3_SECRET_KEY | Credenciales S3 del proyecto, solo en el backend |

El proyecto Vite usa la raíz `frontend`, salida `dist` y `VITE_API_BASE_URL=https://<dominio-api>/api/v1`. La reescritura permite abrir `/propietariologin` directamente. Usa credenciales y datos independientes en las vistas previas.

## Traer los datos publicados a PostgreSQL local

Con Docker activo y las dos variables SUPABASE de arriba, ejecuta cuando quieras una copia:

```powershell
python backend/scripts/copia_postgres.py copiar-a-local
```

El comando pide la contraseña del migrador, descarga el esquema a `backups/`, restaura el dump en una base nueva `matches_copia_…` del contenedor local y consulta el número de partidos con el rol de la API. Puedes abrir esa base en pgAdmin usando la conexión local. Conserva el archivo si falla la restauración. La copia representa el instante de la exportación.

## Comprobación antes de compartir la URL

Comprueba en origen y destino el número de filas de `analytics.matches`, `analytics.teams` y `analytics.match_stat_values`, la revisión en `analytics.alembic_version` y una comparativa conocida. Entra como propietario, registra un partido real y abre la comparativa en una ventana privada. Comprueba los valores y escudos, y verifica que una petición de escritura sin token recibe 401. Repite la copia local y comprueba ese mismo partido y sus estadísticas en pgAdmin.

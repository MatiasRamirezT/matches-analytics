# Fase 2 · Equipos, escudos y competiciones

## Entrega

Equipos y Competiciones permiten elegir un espacio de trabajo y listar, crear, renombrar y eliminar sus registros. La pantalla pide confirmación para los borrados. El formulario normaliza el nombre y la API acepta entre 1 y 150 caracteres una vez retirados los espacios de los extremos.

TanStack Query mantiene listas separadas por recurso y espacio. Al guardar, vuelve a consultar la lista activa. Al cambiar de espacio se descartan el formulario y las confirmaciones del anterior. El identificador de espacio delimita las operaciones en este entorno personal. La autenticación multiusuario queda pendiente.

## API local

Todas las rutas siguientes requieren `?workspace_id=<id>`. Los identificadores de espacio se consultan en `GET /api/v1/workspaces`.

| Método | Ruta relativa a `/api/v1` | Resultado |
|---|---|---|
| GET, POST | `/teams`, `/competitions` | Lista ordenada o alta con respuesta 201. El cuerpo de un alta contiene `name`. |
| GET, PATCH, DELETE | `/teams/{id}`, `/competitions/{id}` | Detalle, edición del nombre o borrado con respuesta 204. |
| POST | `/teams/{id}/logo` | Carga o sustitución mediante el campo multipart `file`. |
| GET, DELETE | `/teams/{id}/logo` | Lectura del PNG o retirada del escudo conservando el equipo. |

El backend usa el rol `matches_app` y el esquema de la Fase 0. PostgreSQL aplica unicidad de nombre por espacio y protege las referencias desde partidos. Una colisión de nombre o un borrado impedido por el historial devuelve 409. Un identificador ajeno al espacio devuelve 404. Las escrituras bloquean la fila correspondiente para coordinar ediciones y cambios de escudo concurrentes.

## Almacenamiento de escudos

El backend comprueba el contenido con Pillow, acepta PNG, JPEG y WebP de hasta 2 MiB y limita las imágenes a 16.777.216 píxeles. Guarda una copia PNG de hasta 512 × 512 píxeles con proporción conservada y nombre generado. PostgreSQL guarda la ruta relativa. Docker Compose conserva los archivos en `backend/uploads/logos/` mediante el montaje existente de `backend/`. Esta carpeta está excluida de Git. La configuración `LOGO_DIR` permite cambiar el destino.

Al sustituir o borrar un escudo, el backend confirma la operación en PostgreSQL antes de retirar el archivo anterior. Una interrupción entre operaciones de disco y base de datos puede dejar un archivo sin referencia. Los respaldos y el futuro despliegue deben contemplar tanto PostgreSQL como los archivos de escudos.

## Verificación

| Comprobación | Resultado observado en esta implementación |
|---|---|
| Vitest y Testing Library | 11 de 11 pruebas aprobadas, cuatro correspondientes a la Fase 2 |
| TypeScript, Vite y ESLint | Compilación y lint completados |
| Validación de escudos | 5 casos de pytest aprobados localmente |
| Recorrido de los manejadores | CRUD de ambos recursos y ciclo del escudo comprobados con una base SQLite temporal |
| Backend en Docker con `db_test` | 56 de 56 pruebas aprobadas en 4,91 s según la salida compartida por Matias. Starlette emitió una advertencia de deprecación por el uso de `httpx` con `TestClient`. |
| Arranque local | Compose construyó las imágenes, informó PostgreSQL como saludable e inició backend y frontend. |
| Revisión manual | Matias confirmó el recorrido en el navegador: el equipo mantuvo el nombre y el escudo tras recargar, y Competiciones rechazó el nombre duplicado. |

Desde la raíz, ejecutar la suite sobre la instancia aislada:

```powershell
docker compose --profile test run --rm tests
```

En `frontend/`, ejecutar `npm test`, `npm run build` y `npm run lint`. Las pruebas de interfaz ejercitan los dos formularios, confirmación de borrado, cambio de espacio, conflictos y carga/retirada del escudo. Las pruebas de backend añadidas cubren el ciclo CRUD en ambos catálogos, alcance por espacio, protección del historial, límites y tipos de imagen y ciclo del archivo en disco.

Para la revisión manual, iniciar los servicios con `docker compose up -d --build backend frontend` y abrir `http://localhost:5173/`. En Equipos, seleccionar un espacio, crear un equipo de prueba, renombrarlo, subir un escudo y comprobar que persiste al recargar. En Competiciones, crear una competición de prueba e intentar duplicar su nombre en el mismo espacio. Las pruebas automatizadas de historial usan partidos temporales en `db_test`.

La Fase 2 queda cerrada. La siguiente fase es la 3, registro transaccional de partidos y estadísticas.

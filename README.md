# Matches Analytics

Plataforma full-stack para el registro, análisis y comparación de
estadísticas de fútbol, orientada al aprendizaje y la aplicación de
conceptos avanzados de bases de datos relacionales.

## Estado del proyecto

Fase 1 completada y validada en el entorno local. Inicio consulta el catálogo de espacios de trabajo
con React, TanStack Query y FastAPI. El menú incluye las páginas previstas
para equipos, competiciones, partidos y comparaciones. El tema inicial es
negro y dorado, con bordes suaves y una variante clara seleccionable.
La Fase 2 está completada y validada en el entorno local. Desde Equipos y Competiciones
se pueden gestionar registros por espacio. Los escudos se cargan en Equipos.
Véanse el [informe de cierre de la Fase 1](docs/PROJECT_STATUS.md) y
las [rutas y comprobaciones de la Fase 2](docs/FASE_2.md).

La Fase 3 incorpora el registro de partidos por espacio con fecha, competición,
marcador y estadísticas opcionales. El guardado es transaccional y la interfaz
comprueba la versión del registro antes de editarlo o borrarlo.
Consulta las [reglas y pruebas de la Fase 3](docs/FASE_3.md).

La Fase 4 incorpora una comparativa pública, promedios por condición e historial directo.
La edición de equipos, escudos, competiciones, partidos y valores estadísticos requiere la clave del propietario.
Consulta el [informe con la configuración y el arranque de la Fase 4](docs/FASE_4.md).

En la Fase 5, la portada abre directamente el comparador. Pulsa las tarjetas Local y Visitante para elegir dos equipos del espacio público. Tras la selección aparecen los filtros, los promedios con sus muestras, las coincidencias y el historial directo. El propietario accede a las herramientas de edición mediante una dirección independiente y su clave.

## Tecnologías

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- TanStack Query
- React Hook Form
- Zod
- Recharts

### Backend

- Python
- FastAPI
- SQLAlchemy 2.x
- Alembic
- Pydantic
- pytest

### Infraestructura

- PostgreSQL 17
- Docker
- Docker Compose
- Git y GitHub

## Arquitectura

```mermaid
flowchart TD
    A["React + TypeScript"] --> B["FastAPI"]
    B --> C["SQLAlchemy"]
    C --> D[("PostgreSQL")]
    E["Alembic"] --> D
    F["pytest"] --> G[("PostgreSQL de pruebas")]
```

## Modelo entidad-relación

```mermaid
erDiagram
    WORKSPACES ||--o{ TEAMS : contains
    WORKSPACES ||--o{ COMPETITIONS : contains
    WORKSPACES ||--o{ MATCHES : contains
    COMPETITIONS ||--o{ MATCHES : organizes
    MATCHES ||--|{ MATCH_PARTICIPANTS : contains
    TEAMS ||--o{ MATCH_PARTICIPANTS : participates
    MATCH_PARTICIPANTS ||--o{ MATCH_STAT_VALUES : records
    STAT_TYPES ||--o{ MATCH_STAT_VALUES : defines
```

### Modelo de datos

| Tabla | Responsabilidad |
|---|---|
| workspaces | Espacios de trabajo independientes |
| teams | Equipos deportivos |
| competitions | Competiciones |
| matches | Encuentros deportivos |
| match_participants | Participantes, condición y goles |
| stat_types | Catálogo extensible de estadísticas |
| match_stat_values | Valores estadísticos por participante |

## Características de base de datos

- Normalización relacional y redundancia controlada para integridad referencial.
- Claves primarias simples y compuestas.
- Claves foráneas compuestas.
- Restricciones CHECK y UNIQUE.
- Índices únicos funcionales.
- Triggers PL/pgSQL.
- Restricciones diferidas.
- Transacciones y rollback.
- Migraciones versionadas.
- Separación de roles y privilegios.
- Catálogo extensible de estadísticas.
- Consultas SQL parametrizadas.

## Seguridad de PostgreSQL

| Rol | Responsabilidad |
|---|---|
| matches_admin | Administración de la instancia |
| matches_migrator | Gestión del esquema y migraciones |
| matches_app | Operaciones sobre los datos de negocio |

## Instalación local

### Requisitos

- Docker Desktop
- Docker Compose
- Git

### Configuración

1. Clonar el repositorio.
2. Copiar `.env.example` como `.env`.
3. Configurar contraseñas únicas para los tres roles de PostgreSQL.
4. Construir e iniciar los servicios.

```bash
docker compose up -d --build
```

5. Aplicar las migraciones.

```bash
docker compose run --rm migrate alembic upgrade head
```

### Servicios

| Servicio | Dirección |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| PostgreSQL | localhost:5432 |

## Pruebas automatizadas

Las pruebas utilizan una instancia aislada de PostgreSQL,
independiente del entorno de desarrollo.

```bash
docker compose --profile test run --rm tests
```

### Resultados de la Fase 0

| Categoría | Pruebas aprobadas |
|---|---:|
| Conexión | 5 |
| Equipos | 6 |
| Partidos | 9 |
| Estadísticas | 12 |
| Espacios de trabajo | 3 |
| Transacciones | 3 |
| Total | 38 |

## Roadmap

- [x] Fase 0 — Infraestructura y modelo relacional
- [x] Fase 1 - Arquitectura base del backend y frontend
- [x] Fase 2 - CRUD de equipos y competiciones, y carga de logos
- [x] Fase 3 — Registro de partidos
- [x] Fase 4 — Motor SQL y acceso público validados en la suite de PostgreSQL.
- [x] Fase 5 — Comparador en portada y acceso directo del propietario
- [x] Fase 6 — Barras de promedios, radar de métricas compartidas y evolución de goles en los cruces directos
- [x] Fase 7 — [Rendimiento SQL medido en PostgreSQL 17](docs/FASE_7.md). Índice por equipo y condición incorporado a Alembic.
- [ ] Fase 8 — Despliegue en producción

## Autor

Matias Ramirez — Estudiante de Tecnología en Desarrollo de Software.

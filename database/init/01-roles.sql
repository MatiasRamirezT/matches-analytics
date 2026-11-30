\set ON_ERROR_STOP on

-- Obtener las contraseñas desde las variables del contenedor.
\getenv migration_password MIGRATION_DB_PASSWORD
\getenv app_password APP_DB_PASSWORD

-- Usuario encargado de ejecutar las migraciones.
CREATE ROLE matches_migrator
    LOGIN
    PASSWORD :'migration_password'
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE;

-- Usuario utilizado por la API.
CREATE ROLE matches_app
    LOGIN
    PASSWORD :'app_password'
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE;

-- Restringir el acceso predeterminado.
REVOKE ALL ON DATABASE matches_analytics FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM PUBLIC;

-- Permitir la conexión a usuarios autorizados.
GRANT CONNECT ON DATABASE matches_analytics
    TO matches_migrator, matches_app;

-- Esquema principal de la aplicación.
CREATE SCHEMA analytics
    AUTHORIZATION matches_migrator;

-- El usuario de la aplicación puede acceder al esquema,
-- pero no crear objetos dentro de él.
GRANT USAGE ON SCHEMA analytics TO matches_app;

-- Configurar el esquema predeterminado.
ALTER ROLE matches_migrator
    IN DATABASE matches_analytics
    SET search_path TO analytics;

ALTER ROLE matches_app
    IN DATABASE matches_analytics
    SET search_path TO analytics;
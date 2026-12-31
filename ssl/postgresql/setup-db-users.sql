-- Database Security: User Management with Least Privilege Principle
-- This script creates application users with minimal necessary permissions

-- Replace every CHANGE_ME with a unique password before running this script

-- Create application role for database access
CREATE ROLE app_users;

-- Create specific user for Django application
CREATE USER django_app WITH PASSWORD 'CHANGE_ME';

-- Grant minimal permissions to django_app user
-- Only grant access to specific database
GRANT CONNECT ON DATABASE chatbot TO django_app;

-- Switch to the application database
\c chatbot;

-- Create schema for application tables if not exists
CREATE SCHEMA IF NOT EXISTS public;

-- Grant schema usage
GRANT USAGE ON SCHEMA public TO django_app;

-- Grant table permissions (read, write, but not create/drop)
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO django_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO django_app;

-- Grant permissions for future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO django_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO django_app;

-- Add django_app to app_users role
GRANT app_users TO django_app;

-- Create read-only user for reporting/monitoring
CREATE USER readonly_user WITH PASSWORD 'CHANGE_ME';
GRANT CONNECT ON DATABASE chatbot TO readonly_user;
GRANT USAGE ON SCHEMA public TO readonly_user;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO readonly_user;

-- Create backup user with limited permissions
CREATE USER backup_user WITH PASSWORD 'CHANGE_ME';
GRANT CONNECT ON DATABASE chatbot TO backup_user;
GRANT USAGE ON SCHEMA public TO backup_user;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO backup_user;

-- Security settings for users
ALTER USER django_app SET statement_timeout = '30s';
ALTER USER django_app SET idle_in_transaction_session_timeout = '60s';
ALTER USER django_app SET lock_timeout = '10s';

ALTER USER readonly_user SET statement_timeout = '60s';
ALTER USER readonly_user SET default_transaction_isolation = 'read committed';

-- Revoke dangerous permissions from public role
REVOKE ALL ON DATABASE chatbot FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM PUBLIC;

-- Security: Prevent users from creating objects in public schema
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CREATE ON SCHEMA public TO postgres;

-- Log security events
SET log_statement = 'all';
SET log_connections = 'on';
SET log_disconnections = 'on';

-- Show created users and their permissions
\du
\l
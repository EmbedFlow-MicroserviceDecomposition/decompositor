#!/bin/bash
# Creates the heroes and villains databases (one PostgreSQL instance) and seeds them with the original data.
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<-SQL
  CREATE USER superman WITH PASSWORD 'superman';
  CREATE DATABASE heroes_database OWNER superman;
  CREATE USER superbad WITH PASSWORD 'superbad';
  CREATE DATABASE villains_database OWNER superbad;
SQL

psql -v ON_ERROR_STOP=1 --username superman --dbname heroes_database -f /seed/heroes.sql
psql -v ON_ERROR_STOP=1 --username superbad --dbname villains_database -f /seed/villains.sql

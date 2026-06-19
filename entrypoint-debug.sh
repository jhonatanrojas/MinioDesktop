#!/bin/bash
set -e

if [ ! -f /var/lib/postgresql/8.4/main/PG_VERSION ]; then
    echo "[entrypoint] Inicializando cluster PostgreSQL 8.4..."
    su - postgres -c "/usr/lib/postgresql/8.4/bin/initdb -D /var/lib/postgresql/8.4/main"
fi

echo "[entrypoint] Iniciando PostgreSQL 8.4..."
su - postgres -c "/usr/lib/postgresql/8.4/bin/pg_ctl -D /var/lib/postgresql/8.4/main -l /var/log/postgresql/postgresql-8.4-main.log start"

echo "[entrypoint] Esperando PostgreSQL..."
RETRIES=30
until su - postgres -c "pg_isready -p 5432" 2>/dev/null || [ $RETRIES -eq 0 ]; do
    RETRIES=$((RETRIES - 1))
    sleep 1
done

if [ $RETRIES -eq 0 ]; then
    echo "[entrypoint] ERROR: PostgreSQL no respondió en 30s"
    echo "=== PG LOG ==="
    cat /var/log/postgresql/postgresql-8.4-main.log 2>/dev/null || echo "No PG log found"
    echo "=== STACK ==="
    ls -la /var/lib/postgresql/8.4/main/ 2>/dev/null | head -10
    echo "=== POSTMASTER.PID ==="
    cat /var/lib/postgresql/8.4/main/postmaster.pid 2>/dev/null || echo "No pid file"
    echo "=== PROCESSES ==="
    ps aux 2>/dev/null | head -20
    exit 1
fi

FLAG="/var/lib/postgresql/.setup_done"
if [ ! -f "$FLAG" ]; then
    echo "[entrypoint] Configurando usuario postgres y base sigespdb..."
    su - postgres -c "psql -c \"ALTER USER postgres WITH PASSWORD 'postgres';\""
    su - postgres -c "createdb -O postgres sigespdb"
    su - postgres -c "psql -d sigespdb -c \"
        CREATE TABLE prueba (
            id SERIAL PRIMARY KEY,
            nombre VARCHAR(100) NOT NULL,
            fecha TIMESTAMP DEFAULT NOW()
        );
        INSERT INTO prueba (nombre) VALUES ('Registro de prueba 1');
        INSERT INTO prueba (nombre) VALUES ('Registro de prueba 2');
        INSERT INTO prueba (nombre) VALUES ('fundaya estuvo aqui');
    \""
    touch "$FLAG"
    echo "[entrypoint] Setup inicial completado."
else
    echo "[entrypoint] Setup inicial ya ejecutado previamente, saltando..."
fi

echo "[entrypoint] Iniciando Apache en primer plano..."
exec apache2ctl -D FOREGROUND

#!/bin/bash

set -e

# ==========================================
# CONFIGURATION
# ==========================================

DB_CONTAINER="postgres-db"
DB_IMAGE="postgres:17"
DB_USER="codebox"
DB_PASSWORD="codebox123"
DB_NAME="mydb"
DB_PORT="5432"
env="local"

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

BACKEND_PORT=5000
FRONTEND_PORT=4200

# ==========================================
# HELPER: KILL PROCESS ON PORT
# ==========================================

kill_port() {
    PORT=$1

    echo "Checking port $PORT..."

    PIDS=$(sudo lsof -ti tcp:"$PORT" || true)

    if [ -n "$PIDS" ]; then
        echo "Killing processes on port $PORT: $PIDS"
        sudo kill $PIDS || true
        sleep 2

        # Force kill if still running
        PIDS=$(sudo lsof -ti tcp:"$PORT" || true)

        if [ -n "$PIDS" ]; then
            sudo kill -9 $PIDS || true
        fi
    else
        echo "Port $PORT is free."
    fi
}

# ==========================================
# 1. STOP EXISTING SERVICES
# ==========================================

echo "Stopping existing services..."

kill_port "$BACKEND_PORT"
kill_port "$FRONTEND_PORT"

# Stop existing PostgreSQL container if running
if docker ps --format '{{.Names}}' | grep -qx "$DB_CONTAINER"; then
    echo "Stopping existing PostgreSQL container..."
    docker stop "$DB_CONTAINER"
fi

# ==========================================
# 2. START POSTGRESQL
# ==========================================

echo "Starting PostgreSQL..."

if docker ps -a --format '{{.Names}}' | grep -qx "$DB_CONTAINER"; then
    docker start "$DB_CONTAINER"
else
    docker run -d \
        --name "$DB_CONTAINER" \
        -e POSTGRES_USER="$DB_USER" \
        -e POSTGRES_PASSWORD="$DB_PASSWORD" \
        -e POSTGRES_DB="$DB_NAME" \
        -p "$DB_PORT:5432" \
        -v postgres_data:/var/lib/postgresql/data \
        "$DB_IMAGE"
fi

echo "Waiting for PostgreSQL..."

until docker exec "$DB_CONTAINER" pg_isready -U "$DB_USER" -d "$DB_NAME" >/dev/null 2>&1; do
    sleep 1
done

echo "PostgreSQL is ready!"

# The backend reads DATABASE_URL from its environment. Run migrations before
# starting the API so the database schema is current.
export DATABASE_URL="postgresql://$DB_USER:$DB_PASSWORD@127.0.0.1:$DB_PORT/$DB_NAME"

echo "Applying database migrations..."
npm --prefix "$PROJECT_ROOT" exec -- nx run server:migrate

# ==========================================
# 3. START FASTAPI BACKEND
# ==========================================

echo "Starting FastAPI..."

gnome-terminal --title="FastAPI Backend" -- bash -c "
    cd '$PROJECT_ROOT' || exit 1
    export DATABASE_URL='$DATABASE_URL'
    npm exec nx run server:serve
    exec bash
"

# ==========================================
# 4. START ANGULAR FRONTEND
# ==========================================

echo "Starting Angular..."

gnome-terminal --title="Angular Frontend" -- bash -c "
  cd '$PROJECT_ROOT' || exit 1
  npm run dev --workspace @codebox/client -- --configuration='$env'
  exec bash
"

echo ""
echo "=========================================="
echo "ALL SERVICES STARTED"
echo "=========================================="
echo "PostgreSQL : localhost:$DB_PORT"
echo "Backend    : localhost:$BACKEND_PORT"
echo "Frontend   : localhost:$FRONTEND_PORT"
echo "=========================================="

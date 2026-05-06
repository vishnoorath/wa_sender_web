#!/bin/bash
set -e

echo "Creating data directory..."
mkdir -p /app/data

echo "=== Making migrations ==="
python /app/manage.py makemigrations campaign_manager --verbosity=2

echo "=== Running migrations ==="
python /app/manage.py migrate --verbosity=2

echo "=== Starting application ==="
exec "$@"

#!/bin/bash
# Script final para tests - sin conflictos

echo "🚀 Ejecutando tests sin conflictos de archivos..."

# Ejecutar tests con configuración optimizada
docker compose exec backend python -m pytest \
    --reuse-db \
    --tb=short \
    -q \
    --durations=10

echo "✅ Tests completados - revisa los resultados arriba"
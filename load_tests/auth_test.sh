#!/bin/bash

# =============================================================================
# DIALOGIX - Authentication Load Test
# =============================================================================
# Prueba de carga para endpoints de autenticación

HOST="https://dialogix.example.com"
AUTH_ENDPOINT="$HOST/api/v1/tenants/token/"

echo "🔥 INICIANDO PRUEBA DE CARGA - AUTENTICACIÓN"
echo "Endpoint: $AUTH_ENDPOINT"
echo "Duración: 60 segundos"
echo "Conexiones concurrentes: 5"
echo "============================================"

# Crear archivo temporal con datos de login
cat > /tmp/auth_data.json << EOF
{
  "username": "test@example.com",
  "password": "testpassword123"
}
EOF

# Script Lua para POST requests
cat > /tmp/auth_script.lua << 'EOF'
wrk.method = "POST"
wrk.body = '{"username": "test@example.com", "password": "testpassword123"}'
wrk.headers["Content-Type"] = "application/json"
EOF

wrk -t2 -c5 -d60s -s /tmp/auth_script.lua "$AUTH_ENDPOINT"

echo "✅ Prueba completada"

# Limpiar archivos temporales
rm -f /tmp/auth_data.json /tmp/auth_script.lua
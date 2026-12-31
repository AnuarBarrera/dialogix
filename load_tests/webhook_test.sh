#!/bin/bash

# =============================================================================
# DIALOGIX - Webhook Load Test
# =============================================================================
# Prueba de carga para el webhook de Gmail

HOST="https://dialogix.example.com"
WEBHOOK_ENDPOINT="$HOST/api/v1/channels/gmail/webhook/"

echo "🔥 INICIANDO PRUEBA DE CARGA - WEBHOOK"
echo "Endpoint: $WEBHOOK_ENDPOINT"
echo "Duración: 45 segundos"
echo "Conexiones concurrentes: 8"
echo "============================================"

# Script Lua para simular POST requests de Pub/Sub
cat > /tmp/webhook_script.lua << 'EOF'
wrk.method = "POST"
wrk.body = '{"message": {"data": "eyJ0ZXN0IjogInRydWUifQ==", "messageId": "test-123", "publishTime": "2024-01-01T00:00:00Z"}}'
wrk.headers["Content-Type"] = "application/json"
wrk.headers["Authorization"] = "Bearer fake-jwt-token-for-testing"
EOF

wrk -t4 -c8 -d45s -s /tmp/webhook_script.lua "$WEBHOOK_ENDPOINT"

echo "✅ Prueba completada"

# Limpiar archivo temporal
rm -f /tmp/webhook_script.lua
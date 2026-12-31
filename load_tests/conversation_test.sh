#!/bin/bash

# =============================================================================
# DIALOGIX - Conversation Load Test
# =============================================================================
# Prueba de carga para endpoints de conversación

HOST="https://dialogix.example.com"
CONVERSATIONS_ENDPOINT="$HOST/api/v1/conversations/conversations/"

echo "🔥 INICIANDO PRUEBA DE CARGA - CONVERSACIONES"
echo "Endpoint: $CONVERSATIONS_ENDPOINT"
echo "Duración: 60 segundos"
echo "Conexiones concurrentes: 6"
echo "============================================"

# Script Lua para POST requests de conversaciones
cat > /tmp/conversation_script.lua << 'EOF'
wrk.method = "POST"
wrk.body = '{"channel_type": "email", "external_user_id": "test-user-123", "initial_message": "Hello, this is a test message"}'
wrk.headers["Content-Type"] = "application/json"
wrk.headers["Authorization"] = "Bearer fake-jwt-token-for-testing"
EOF

wrk -t3 -c6 -d60s -s /tmp/conversation_script.lua "$CONVERSATIONS_ENDPOINT"

echo "✅ Prueba completada"

# Limpiar archivo temporal
rm -f /tmp/conversation_script.lua
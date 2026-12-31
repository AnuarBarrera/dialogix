#!/bin/bash

# =============================================================================
# DIALOGIX - Load Testing Suite
# =============================================================================
# Ejecuta todas las pruebas de carga de forma gradual

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
RESULTS_DIR="$SCRIPT_DIR/results"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

echo "🚀 INICIANDO SUITE DE PRUEBAS DE CARGA - DIALOGIX"
echo "Timestamp: $TIMESTAMP"
echo "=========================================================="

# Crear directorio de resultados
mkdir -p "$RESULTS_DIR"

# Función para ejecutar prueba y guardar resultado
run_test() {
    local test_name=$1
    local script_path=$2

    echo ""
    echo "▶️  Ejecutando: $test_name"
    echo "================================================"

    bash "$script_path" | tee "$RESULTS_DIR/${test_name}_${TIMESTAMP}.log"

    echo "💤 Pausa de 30 segundos antes de la siguiente prueba..."
    sleep 30
}

# 1. Prueba básica de health check
run_test "health_check" "$SCRIPT_DIR/basic_health_test.sh"

# 2. Prueba de autenticación
run_test "authentication" "$SCRIPT_DIR/auth_test.sh"

# 3. Prueba de webhook
run_test "webhook" "$SCRIPT_DIR/webhook_test.sh"

# 4. Prueba de conversaciones
run_test "conversations" "$SCRIPT_DIR/conversation_test.sh"

echo ""
echo "🎉 TODAS LAS PRUEBAS COMPLETADAS"
echo "📊 Resultados guardados en: $RESULTS_DIR"
echo "=========================================================="

# Generar resumen de recursos
echo ""
echo "📈 RESUMEN DE RECURSOS DEL SISTEMA:"
echo "-----------------------------------"
echo "CPU Usage:"
top -bn1 | grep "Cpu(s)" | awk '{print $2 $3 $4 $5}'

echo ""
echo "Memory Usage:"
free -h

echo ""
echo "Disk Usage:"
df -h /

echo ""
echo "Active Docker Containers:"
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

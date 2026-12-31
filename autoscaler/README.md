# 🚀 RQ Worker Autoscaler

Sistema inteligente de autoescalado para workers de RQ que se ejecuta como contenedor Docker.

## 🎯 Características

- **Autoescalado inteligente**: Escala workers basándose en la carga de la cola RQ
- **Prevención de fluctuaciones**: Usa timers para evitar escalado constante
- **Configuración flexible**: Totalmente configurable via variables de entorno  
- **Monitoreo en tiempo real**: Logs detallados del estado y acciones
- **Integración nativa con Docker**: No requiere crontab ni acceso al host

## ⚙️ Configuración

### Variables de Entorno

| Variable | Descripción | Valor por defecto |
|----------|-------------|------------------|
| `REDIS_HOST` | Host de Redis | `redis` |
| `REDIS_PORT` | Puerto de Redis | `6379` |
| `REDIS_DB` | Base de datos Redis | `0` |
| `QUEUE_NAME` | Nombre de la cola RQ | `default` |
| `WORKER_SERVICE_NAME` | Nombre del servicio worker | `rqworker` |
| `JOBS_PER_WORKER` | Trabajos por worker | `50` |
| `MAX_WORKERS` | Máximo número de workers | `10` |
| `MIN_WORKERS` | Mínimo número de workers | `1` |
| `SCALE_UP_THRESHOLD` | Segundos antes de escalar hacia arriba | `10` |
| `SCALE_DOWN_THRESHOLD` | Segundos antes de escalar hacia abajo | `300` |

### Reglas de Escalado

1. **Scale Up**: Si la demanda es alta durante `SCALE_UP_THRESHOLD` segundos
2. **Scale Down**: Si la demanda es baja durante `SCALE_DOWN_THRESHOLD` segundos  
3. **Estabilidad**: Evita cambios constantes usando timers inteligentes

## Uso

### 1. Construcción y ejecución
```bash
# Construir y ejecutar solo el autoscaler
sudo docker compose up -d --build autoscaler

# Ver logs del autoscaler
sudo docker compose logs -f autoscaler
```

### 2. Monitoreo
```bash
# Estado de todos los workers
sudo docker compose ps rqworker

# Logs en tiempo real
sudo docker compose logs -f autoscaler
```

### 3. Configuración personalizada
```bash
# Editar variables de entorno en docker-compose.yml (en desarollo, en produccion usar docker-compose.prod.yml)
nano docker-compose.yml

# Reiniciar con nueva configuración
sudo docker compose restart autoscaler
```

## 📊 Ejemplo de Logs

```
2025-09-01 23:15:30 - INFO - 🚀 RQ Autoscaler iniciado
2025-09-01 23:15:30 - INFO - 📊 Configuración: 50 jobs/worker, 1-10 workers, queue: default
2025-09-01 23:15:30 - INFO - ✅ Conectado a Redis: redis:6379
2025-09-01 23:15:30 - INFO - 📊 Estado: 0 jobs en cola, 1 workers activos, 1 workers deseados
2025-09-01 23:16:00 - INFO - 📊 Estado: 150 jobs en cola, 1 workers activos, 3 workers deseados
2025-09-01 23:16:10 - INFO - 🎯 Escalando UP: 1 → 3 workers
2025-09-01 23:16:12 - INFO - ✅ Escalado UP completado exitosamente
```

## 🔧 Troubleshooting

### El autoscaler no puede conectarse a Redis
```bash
# Verificar que Redis esté corriendo
sudo docker compose ps redis

# Verificar conexión de red
sudo docker compose exec autoscaler ping redis
```

### No se pueden escalar los workers
```bash
# Verificar acceso al socket Docker
sudo docker compose logs autoscaler | grep "docker compose"

# Verificar permisos del socket Docker
ls -la /var/run/docker.sock
```

### Workers no responden al escalado
```bash
# Ver estado de workers
sudo docker compose ps rqworker

# Revisar logs de workers
sudo docker compose logs rqworker
```

## 🚨 Migración desde Crontab

Si tenías autoescalado con crontab:

1. **Desactivar crontab**:
   ```bash
   chmod +x disable_crontab_autoscale.sh
   ./disable_crontab_autoscale.sh
   ```

2. **Remover entrada de crontab**:
   ```bash
   crontab -e
   # Comentar/eliminar líneas de la tarea
   ```

3. **Activar nuevo sistema**:
   ```bash
   sudo docker compose up -d --build autoscaler
   ```

## 🎛️ Configuraciones Recomendadas

### Entorno de Desarrollo
- `MIN_WORKERS=1`
- `MAX_WORKERS=3` 
- `JOBS_PER_WORKER=10`

### Entorno de Producción
- `MIN_WORKERS=2`
- `MAX_WORKERS=20`
- `JOBS_PER_WORKER=50`
- `SCALE_UP_THRESHOLD=30`
- `SCALE_DOWN_THRESHOLD=600`

### Alta Concurrencia
- `MIN_WORKERS=5`
- `MAX_WORKERS=50`
- `JOBS_PER_WORKER=100`
- `SCALE_UP_THRESHOLD=5`
- `SCALE_DOWN_THRESHOLD=300`

#!/usr/bin/env python3
"""
RQ Worker Autoscaler for Docker Compose
Monitorea la cola de RQ y escala automáticamente los workers según la demanda.
"""

import os
import time
import redis
import subprocess
import logging
import schedule
from datetime import datetime

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RQAutoscaler:
    def __init__(self):
        # Configuración desde variables de entorno
        self.redis_host = os.getenv('REDIS_HOST', 'redis')
        self.redis_port = int(os.getenv('REDIS_PORT', 6379))
        self.redis_db = int(os.getenv('REDIS_DB', 0))
        self.redis_password = os.getenv('REDIS_PASSWORD')
        
        self.queue_name = os.getenv('QUEUE_NAME', 'default')
        self.worker_service_name = os.getenv('WORKER_SERVICE_NAME', 'rqworker')
        
        # Reglas de escalado
        self.jobs_per_worker = int(os.getenv('JOBS_PER_WORKER', 50))
        self.max_workers = int(os.getenv('MAX_WORKERS', 10))
        self.min_workers = int(os.getenv('MIN_WORKERS', 1))
        
        # Configuración de escalado
        self.scale_up_threshold = int(os.getenv('SCALE_UP_THRESHOLD', 5))  # segundos de alta carga
        self.scale_down_threshold = int(os.getenv('SCALE_DOWN_THRESHOLD', 300))  # segundos de baja carga
        
        # Estado interno
        self.high_load_start = None
        self.low_load_start = None
        self.last_scale_action = None
        
        # Conexión a Redis
        self.redis_client = None
        self.connect_to_redis()
        
        logger.info(f"🚀 RQ Autoscaler iniciado")
        logger.info(f"📊 Configuración: {self.jobs_per_worker} jobs/worker, "
                   f"{self.min_workers}-{self.max_workers} workers, "
                   f"queue: {self.queue_name}")

    def connect_to_redis(self):
        """Establece conexión con Redis con reintentos"""
        max_retries = 5
        for attempt in range(max_retries):
            try:
                self.redis_client = redis.Redis(
                    host=self.redis_host,
                    port=self.redis_port,
                    db=self.redis_db,
                    password=self.redis_password,
                    decode_responses=True,
                    socket_timeout=5
                )
                # Probar conexión
                self.redis_client.ping()
                logger.info(f"✅ Conectado a Redis: {self.redis_host}:{self.redis_port}")
                return
            except Exception as e:
                logger.warning(f"❌ Error conectando a Redis (intento {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2)
        
        raise Exception("No se pudo conectar a Redis después de varios intentos")

    def get_queue_length(self):
        """Obtiene la longitud de la cola RQ"""
        try:
            queue_key = f"rq:queue:{self.queue_name}"
            length = self.redis_client.llen(queue_key)
            return length
        except Exception as e:
            logger.error(f"❌ Error obteniendo longitud de cola: {e}")
            return None

    def get_current_workers(self):
        """Obtiene el número actual de workers activos"""
        try:
            # Usar docker ps directamente para contar contenedores activos del worker
            command = [
                'docker', 'ps', 
                '--filter', f'name=dialogix-{self.worker_service_name}',
                '--filter', 'status=running',
                '--format', 'table {{.Names}}\t{{.Status}}'
            ]
            result = subprocess.run(command, capture_output=True, text=True)
            
            # Loguear siempre la salida para depuración
            if result.stdout:
                logger.info(f"Salida de 'docker ps':\n{result.stdout}")
            if result.stderr:
                logger.warning(f"Salida de error de 'docker ps':\n{result.stderr}")

            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                # Contar líneas válidas (excluyendo cabecera)
                if len(lines) <= 1:
                    workers = 0
                else:
                    workers = len(lines) - 1  # -1 por la cabecera
                logger.info(f"Workers '{self.worker_service_name}' activos encontrados: {workers}")
                return workers
            else:
                logger.error(f"❌ Error ejecutando docker ps: {result.stderr}")
                return None
        except Exception as e:
            logger.error(f"❌ Error obteniendo workers actuales: {e}")
            return None

    def scale_workers(self, target_workers):
        """Escala los workers al número objetivo"""
        try:
            logger.info(f"🔄 Ejecutando comando de escalado para {target_workers} workers...")
            
            # Usamos el comando 'up --scale' de Docker Compose v2 solo para el servicio específico.
            command = [
                'docker', 'compose',
                '--file', '/workspace/docker-compose.prod.yml',
                'up',
                '--scale',
                f'{self.worker_service_name}={target_workers}',
                '--no-recreate',  # Evita reiniciar los workers que ya están corriendo
                '--no-deps',      # No inicia servicios dependientes 
                '-d',             # Modo detached
                self.worker_service_name  # Solo escalar este servicio
            ]
            result = subprocess.run(command, capture_output=True, text=True)

            # Loguear siempre la salida para depuración
            if result.stdout:
                logger.info(f"Salida de 'up --scale':\n{result.stdout}")
            if result.stderr:
                logger.warning(f"Salida de error de 'up --scale':\n{result.stderr}")
            
            if result.returncode == 0:
                logger.info(f"✅ Comando de escalado para {target_workers} workers finalizado.")
                self.last_scale_action = datetime.now()
                return True
            else:
                logger.error(f"❌ Error en el comando de escalado: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error en la función de escalado: {e}")
            return False

    def calculate_desired_workers(self, job_count):
        """Calcula el número deseado de workers basado en la carga"""
        if job_count == 0:
            return self.min_workers
        
        # Cálculo básico
        desired = (job_count + self.jobs_per_worker - 1) // self.jobs_per_worker
        
        # Aplicar límites
        desired = max(self.min_workers, min(desired, self.max_workers))
        
        return desired

    def should_scale_up(self, current_workers, desired_workers):
        """Determina si se debe escalar hacia arriba"""
        if desired_workers <= current_workers:
            self.high_load_start = None
            return False
        
        now = datetime.now()
        if self.high_load_start is None:
            self.high_load_start = now
            return False
        
        # Esperar un poco antes de escalar hacia arriba
        if (now - self.high_load_start).total_seconds() >= self.scale_up_threshold:
            self.high_load_start = None
            return True
        
        return False

    def should_scale_down(self, current_workers, desired_workers):
        """Determina si se debe escalar hacia abajo"""
        if desired_workers >= current_workers:
            self.low_load_start = None
            return False
        
        now = datetime.now()
        if self.low_load_start is None:
            self.low_load_start = now
            return False
        
        # Esperar más tiempo antes de escalar hacia abajo
        if (now - self.low_load_start).total_seconds() >= self.scale_down_threshold:
            self.low_load_start = None
            return True
        
        return False

    def check_and_scale(self):
        """Función principal que verifica y escala si es necesario"""
        try:
            # Obtener métricas actuales
            job_count = self.get_queue_length()
            current_workers = self.get_current_workers()
            
            if job_count is None or current_workers is None:
                logger.warning("⚠️  No se pudieron obtener las métricas, saltando ciclo")
                return
            
            # Calcular workers deseados
            desired_workers = self.calculate_desired_workers(job_count)
            
            logger.info(f"📊 Estado: {job_count} jobs en cola, "
                       f"{current_workers} workers activos, "
                       f"{desired_workers} workers deseados")
            
            # Determinar si es necesario escalar
            if current_workers == desired_workers:
                # Reset timers cuando estamos en el estado deseado
                self.high_load_start = None
                self.low_load_start = None
                return
            
            scale_needed = False
            action_type = ""
            
            if desired_workers > current_workers:
                if self.should_scale_up(current_workers, desired_workers):
                    scale_needed = True
                    action_type = "UP"
            elif desired_workers < current_workers:
                if self.should_scale_down(current_workers, desired_workers):
                    scale_needed = True
                    action_type = "DOWN"
            
            if scale_needed:
                logger.info(f"🎯 Escalando {action_type}: {current_workers} → {desired_workers} workers")
                success = self.scale_workers(desired_workers)
                
                if success:
                    logger.info(f"✅ Escalado {action_type} completado exitosamente")
                else:
                    logger.error(f"❌ Fallo en escalado {action_type}")
            
        except Exception as e:
            logger.error(f"❌ Error en check_and_scale: {e}")

    def run_forever(self):
        """Ejecuta el autoscaler de forma continua"""
        logger.info("🔄 Iniciando monitoreo continuo...")
        
        # Programar ejecución cada 30 segundos
        schedule.every(30).seconds.do(self.check_and_scale)
        
        # Ejecución inicial
        self.check_and_scale()
        
        # Loop principal
        while True:
            schedule.run_pending()
            time.sleep(1)

if __name__ == "__main__":
    try:
        autoscaler = RQAutoscaler()
        autoscaler.run_forever()
    except KeyboardInterrupt:
        logger.info("🛑 Autoscaler detenido por usuario")
    except Exception as e:
        logger.error(f"💥 Error fatal en autoscaler: {e}")
        raise
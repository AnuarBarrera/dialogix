from core.ai_processing.domain.entities import AIModel, ProcessingResult
from core.ai_processing.domain.value_objects import ModelConfiguration, ConfidenceScore
from typing import Optional

class AIModelAggregate:
    def __init__(self, ai_model: AIModel):
        self._ai_model = ai_model

    @property
    def ai_model(self) -> AIModel:
        return self._ai_model

    def configure_model(self, config: ModelConfiguration):
        print(f"Configurando modelo {self._ai_model.model_id}...")
        self._ai_model.configuration = config.settings
        # Regla de negocio: Configuración del modelo debe ser válida para el provider
        if not self._ai_model.validate_config():
            raise ValueError("Invalid model configuration.")

    def process_message(self, message_content: str) -> ProcessingResult:
        print(f"Procesando mensaje con modelo {self._ai_model.model_id}...")
        analysis = self._ai_model.analyze(message_content)
        generated_response = self._ai_model.generate_response(message_content)
        
        # Simulación de lógica de control de costos
        estimated_cost = self._ai_model.estimate_cost(len(message_content.split())) # Ejemplo simple
        print(f"Costo estimado de procesamiento: {estimated_cost}")
        # Aquí se verificaría el presupuesto del tenant y se lanzaría un evento si se excede

        return ProcessingResult(
            result_id="res-" + str(hash(message_content)), # ID simple
            input_message=message_content,
            analysis=analysis,
            generated_response=generated_response,
            confidence=analysis.get("confidence", 0.0),
            processing_time=0.5 # Simulación
        )

    def switch_model(self, new_model_id: str):
        print(f"Cambiando de modelo {self._ai_model.model_id} a {new_model_id}...")
        # Lógica para cambiar el modelo (ej. failover)

class ProcessingSessionAggregate:
    def __init__(self, processing_result: ProcessingResult):
        self._processing_result = processing_result

    @property
    def processing_result(self) -> ProcessingResult:
        return self._processing_result

    def track_metrics(self):
        print(f"Registrando métricas para la sesión de procesamiento {self._processing_result.result_id}...")
        # Regla de negocio: Registrar métricas de rendimiento por modelo
        # Guardar tiempo, costo, y accuracy metrics

    def cache_result(self):
        print(f"Cacheando resultado para la sesión de procesamiento {self._processing_result.result_id}...")
        # Regla de negocio: Cachear respuestas para queries similares

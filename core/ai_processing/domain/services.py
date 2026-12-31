import abc

from .entities import AIModel, ProcessingResult


class AIAdapter(abc.ABC):
    """Abstract interface for an external AI service adapter."""

    @abc.abstractmethod
    def generate_response(self, model: AIModel, prompt: str) -> ProcessingResult:
        raise NotImplementedError


class ResponseGenerator:
    """Domain service to generate responses using a specific model."""

    def __init__(self, ai_adapter: AIAdapter):
        self.ai_adapter = ai_adapter

    def generate(self, model: AIModel, prompt: str) -> ProcessingResult:
        # Here you could add more logic, like pre-processing the prompt
        # or handling specific errors from the adapter.
        try:
            result = self.ai_adapter.generate_response(model, prompt)
            return result
        except Exception as e:
            # Potentially switch to a backup model
            print(f"Error generating response: {e}")
            # For now, just re-raise
            raise
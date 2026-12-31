
from abc import ABC, abstractmethod
from typing import Dict, Any

class AIModelAdapter(ABC):
    """
    Puerto (Interfaz) para interactuar con un proveedor de IA.
    Define el contrato que cualquier adaptador de IA debe seguir (Implementador del Bridge).
    """

    @property
    @abstractmethod
    def provider(self) -> str:
        """Nombre del proveedor de IA."""
        pass

    @abstractmethod
    def analyze_text(self, text: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analiza un texto para extraer información como intención, entidades, etc.
        """
        pass

    @abstractmethod
    def generate_response(self, prompt: str, config: Dict[str, Any]) -> str:
        """
        Genera una respuesta de texto basada en un prompt.
        """
        pass

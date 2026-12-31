
from abc import ABC, abstractmethod
from typing import Dict, Any

class ChannelAdapter(ABC):
    """
    Puerto (Interfaz) para interactuar con un canal de comunicación.
    Define el contrato que cualquier adaptador de canal debe seguir (Producto).
    """

    @abstractmethod
    def send_message(self, recipient: str, message: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Envía un mensaje a un destinatario a través del canal.
        """
        pass

    @abstractmethod
    def receive_message(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Procesa un mensaje entrante (ej. de un webhook).
        """
        pass

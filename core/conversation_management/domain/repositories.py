
from abc import ABC, abstractmethod
from typing import Optional
import uuid

from .models import Conversation

class ConversationRepository(ABC):
    """
    Interfaz del Repositorio de Conversaciones.
    Define el contrato para la persistencia de los agregados de Conversación.
    """

    @abstractmethod
    def get_by_id(self, conversation_id: uuid.UUID) -> Optional[Conversation]:
        """
        Recupera una conversación por su ID.
        """
        pass

    @abstractmethod
    def save(self, conversation: Conversation):
        """
        Guarda (crea o actualiza) una conversación.
        """
        pass

    @abstractmethod
    def get_active_conversation(self, user_id: str, channel_id: uuid.UUID) -> Optional[Conversation]:
        """
        Busca una conversación activa para un usuario en un canal específico.
        """
        pass

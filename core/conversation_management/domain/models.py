from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
import uuid

class ConversationState(Enum):
    """
    Value Object que representa los estados posibles de una conversación.
    """
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    PENDING_ESCALATION = "PENDING_ESCALATION"


@dataclass
class Message:
    """
    Entidad que representa un mensaje dentro de una conversación.
    Es identificada por su ID dentro del contexto del agregado Conversation.
    """
    content: str
    sender: str  # Podría ser "USER" o "BOT" o un ID de agente
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Conversation:
    """
    Raíz del Agregado de Conversación.
    Responsable de mantener la consistencia de la conversación y sus mensajes.
    """
    tenant_id: uuid.UUID
    user_id: str  # ID del usuario final en el canal
    channel_id: uuid.UUID
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    state: ConversationState = ConversationState.ACTIVE
    messages: List[Message] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def add_message(self, content: str, sender: str):
        """
        Añade un mensaje a la conversación y actualiza el estado.
        """
        if self.state == ConversationState.CLOSED:
            raise ValueError("Cannot add messages to a closed conversation.")
        
        new_message = Message(content=content, sender=sender)
        self.messages.append(new_message)
        self.updated_at = datetime.now(timezone.utc)

    def close(self):
        """
        Cierra la conversación.
        """
        if self.state == ConversationState.CLOSED:
            return  # Es idempotente
        
        self.state = ConversationState.CLOSED
        self.updated_at = datetime.now(timezone.utc)

    def request_escalation(self):
        """
        Marca la conversación para ser escalada a un agente humano.
        """
        if self.state != ConversationState.ACTIVE:
            raise ValueError("Only active conversations can be escalated.")
            
        self.state = ConversationState.PENDING_ESCALATION
        self.updated_at = datetime.now(timezone.utc)
from dataclasses import dataclass
from datetime import datetime
import uuid

@dataclass(frozen=True)
class MessageDTO:
    """
    DTO para representar un mensaje.
    """
    id: uuid.UUID
    content: str
    sender: str
    timestamp: datetime

@dataclass(frozen=True)
class ConversationDTO:
    """
    DTO para representar una conversación completa.
    """
    id: uuid.UUID
    tenant_id: uuid.UUID
    user_id: str
    channel_id: uuid.UUID
    state: str
    messages: list[MessageDTO]
    created_at: datetime
    updated_at: datetime
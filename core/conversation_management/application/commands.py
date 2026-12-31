from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any

@dataclass
class StartConversationCommand:
    conversation_id: str
    customer_id: str
    channel: str
    initial_message_content: str
    initial_message_timestamp: datetime
    initial_message_metadata: Optional[Dict[str, Any]] = None

@dataclass
class AddMessageCommand:
    conversation_id: str
    message_id: str
    sender_type: str
    content: str
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class EscalateConversationCommand:
    conversation_id: str
    reason: str

@dataclass
class CloseConversationCommand:
    conversation_id: str
    reason: str

@dataclass
class PauseConversationCommand:
    conversation_id: str

@dataclass
class ContinueConversationCommand:
    conversation_id: str

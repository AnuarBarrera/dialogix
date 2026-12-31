import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessMessageCommand:
    tenant_id: uuid.UUID
    message_id: uuid.UUID
    prompt: str
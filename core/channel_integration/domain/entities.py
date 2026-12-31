from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
import uuid

from core.channel_integration.domain.value_objects import ChannelType, ContactInfo, ChannelConfiguration

@dataclass
class Channel:
    tenant_id: uuid.UUID
    type: ChannelType
    configuration: ChannelConfiguration
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    credentials: Optional[dict] = None
    is_active: bool = False

    def connect(self):
        # Lógica para validar configuración y conectar
        self.is_active = True

    def disconnect(self):
        self.is_active = False

    def validate_config(self) -> bool:
        return all([self.configuration.api_key, self.configuration.api_secret])

@dataclass
class Customer:
    tenant_id: uuid.UUID
    contact_info: List[ContactInfo]
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    preferred_channel: Optional[ChannelType] = None
    name: Optional[str] = None

    def identify(self, name: str, contact: ContactInfo):
        if contact not in self.contact_info:
            self.contact_info.append(contact)
        if not self.name and name:
            self.name = name

    def update_preferences(self, preferred_channel: ChannelType):
        self.preferred_channel = preferred_channel
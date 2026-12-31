from dataclasses import dataclass
import uuid
from core.channel_integration.domain.value_objects import ChannelType

@dataclass
class ConnectChannelDTO:
    tenant_id: uuid.UUID
    channel_type: str
    api_key: str
    api_secret: str

@dataclass
class IdentifyCustomerDTO:
    tenant_id: uuid.UUID
    name: str
    contact_value: str

@dataclass
class ChannelDTO:
    id: uuid.UUID
    tenant_id: uuid.UUID
    type: str
    is_active: bool

@dataclass
class CustomerDTO:
    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    contact_info: list[str]
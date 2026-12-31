from dataclasses import dataclass
from typing import Dict, Any, Optional

@dataclass
class ConnectChannelCommand:
    channel_id: str
    channel_type: str
    configuration: Dict[str, Any]
    tenant_id: str

@dataclass
class DisconnectChannelCommand:
    channel_id: str

@dataclass
class SendMessageCommand:
    channel_id: str
    recipient: str
    message_content: str

@dataclass
class RegisterCustomerCommand:
    customer_id: str
    contact_info: Dict[str, Any]
    tenant_id: str
    preferred_channel: Optional[str] = None

@dataclass
class UpdateCustomerInfoCommand:
    customer_id: str
    new_contact_info: Dict[str, Any]

@dataclass
class SetCustomerPreferencesCommand:
    customer_id: str
    preferred_channel: str

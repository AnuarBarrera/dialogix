from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, Any

class ChannelType(Enum):
    EMAIL = "EMAIL"
    WEBHOOK = "webhook" # Added for completeness

@dataclass(frozen=True)
class ContactInfo:
    value: str

@dataclass(frozen=True)
class ChannelConfiguration:
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    credentials: Optional[Dict[str, Any]] = field(default_factory=dict)
    user_email: Optional[str] = None

@dataclass(frozen=True)
class RateLimits:
    max_requests: int
    time_window_seconds: int


from dataclasses import dataclass

@dataclass(frozen=True)
class MessageContent:
    text: str
    # Podría incluir otros tipos de contenido como URL de imagen, etc.

@dataclass(frozen=True)
class ConversationStatus:
    status: str  # e.g., "active", "paused", "closed", "escalated", "closed_inactive"

    def __post_init__(self):
        valid_statuses = {"active", "paused", "closed", "escalated", "closed_inactive"}
        if self.status not in valid_statuses:
            raise ValueError(f"Invalid conversation status: {self.status}")

@dataclass(frozen=True)
class Priority:
    level: str  # e.g., "low", "medium", "high"

    def __post_init__(self):
        valid_levels = {"low", "medium", "high"}
        if self.level not in valid_levels:
            raise ValueError(f"Invalid priority level: {self.level}")

@dataclass(frozen=True)
class Intent:
    name: str
    confidence: float

    def __post_init__(self):
        if not (0.0 <= self.confidence <= 1.0):
            raise ValueError("Confidence must be between 0.0 and 1.0")

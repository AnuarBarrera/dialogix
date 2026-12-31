import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class AIModelDTO:
    model_id: uuid.UUID
    provider: str
    model_name: str


@dataclass(frozen=True)
class ProcessingResultDTO:
    result_id: uuid.UUID
    generated_response: str
    confidence: float
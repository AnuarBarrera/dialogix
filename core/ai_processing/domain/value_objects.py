from dataclasses import dataclass
from enum import Enum


class AIProvider(Enum):
    GEMINI = "gemini"


@dataclass(frozen=True)
class ModelConfiguration:
    model_name: str
    temperature: float = 0.7
    max_tokens: int = 1024


@dataclass(frozen=True)
class AnalysisResult:
    intent: str
    entities: dict
    sentiment: str


@dataclass(frozen=True)
class ConfidenceScore:
    score: float

    def __post_init__(self):
        if not 0.0 <= self.score <= 1.0:
            raise ValueError("Confidence score must be between 0 and 1.")

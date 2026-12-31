import uuid
from dataclasses import dataclass, field
from decimal import Decimal

from .value_objects import AIProvider, ModelConfiguration


@dataclass
class AIModel:
    model_id: uuid.UUID = field(default_factory=uuid.uuid4)
    tenant_id: uuid.UUID = field(default_factory=uuid.uuid4)  # Belongs to a tenant
    provider: AIProvider = AIProvider.GEMINI
    config: ModelConfiguration = field(
        default_factory=lambda: ModelConfiguration(model_name="gemini-2.5-flash")
    )
    is_active: bool = True
    cost_per_request: Decimal = Decimal("0.0015")

    def estimate_cost(self, num_requests: int = 1) -> Decimal:
        return self.cost_per_request * Decimal(num_requests)

    def switch_to_backup(self, backup_model_config: ModelConfiguration):
        """Switches to a backup model configuration in case of failure."""
        self.config = backup_model_config
        # In a real scenario, you might want to lower the cost as well
        # or raise a domain event.


@dataclass
class ProcessingResult:
    result_id: uuid.UUID = field(default_factory=uuid.uuid4)
    message_id: uuid.UUID = field(default_factory=uuid.uuid4)
    generated_response: str = ""
    confidence: float = 1.0
    model_used: AIModel = field(default_factory=AIModel)
    processing_time_ms: int = 0

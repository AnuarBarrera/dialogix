import uuid
from dataclasses import dataclass
from typing import List, Optional, Dict, Any

# --- Comandos ---

@dataclass(frozen=True)
class CreateEscalationRuleCommand:
    """Comando para crear una nueva regla de escalación"""
    tenant_id: uuid.UUID
    rule_type: str  # 'domain', 'user', 'message_reason'
    message_reason: Optional[str]
    conditions: Dict[str, Any]
    actions: List[Dict[str, Any]]
    priority: int = 50  # Default priority in the valid range (1-100)

@dataclass(frozen=True)
class UpdateEscalationRuleCommand:
    """Comando para actualizar una regla de escalación existente"""
    rule_id: uuid.UUID
    tenant_id: uuid.UUID
    rule_type: str
    message_reason: Optional[str]
    conditions: Dict[str, Any]
    actions: List[Dict[str, Any]]
    priority: int

@dataclass(frozen=True)
class DeleteEscalationRuleCommand:
    """Comando para eliminar una regla de escalación"""
    rule_id: uuid.UUID
    tenant_id: uuid.UUID

@dataclass(frozen=True)
class CreateEscalationCaseCommand:
    """Comando para crear un nuevo caso de escalación"""
    tenant_id: uuid.UUID
    conversation_id: uuid.UUID
    reason: str

# --- DTOs ---

@dataclass(frozen=True)
class RoutingRuleDTO:
    """DTO para representar una regla de enrutamiento"""
    rule_id: uuid.UUID
    tenant_id: uuid.UUID
    rule_type: str
    conditions: List[Dict[str, Any]]
    actions: List[Dict[str, Any]]
    priority: int
    active: bool

@dataclass(frozen=True)
class EscalationRuleDTO:
    """DTO para representar una regla de escalación"""
    rule_id: uuid.UUID
    tenant_id: uuid.UUID
    rule_type: str
    message_reason: Optional[str]
    conditions: Dict[str, Any]
    actions: List[Dict[str, Any]]
    action_type: str
    forward_email: Optional[str]
    reply_template: Optional[str]
    created_at: str
    updated_at: str
    priority: int
    active: bool

@dataclass(frozen=True)
class EscalationLogDTO:
    """DTO para representar un registro de escalación"""
    log_id: uuid.UUID
    tenant_id: uuid.UUID
    message_id: uuid.UUID
    rule_applied: EscalationRuleDTO
    action_taken: str
    timestamp: str
    details: Dict[str, Any]

@dataclass(frozen=True)
class EscalationCaseDTO:
    """DTO para representar un caso de escalación"""
    case_id: uuid.UUID
    tenant_id: uuid.UUID
    conversation_id: uuid.UUID
    reason: str
    status: str
    assigned_agent_id: Optional[uuid.UUID]
    created_at: str

@dataclass(frozen=True)
class ErrorInteractionDTO:
    """DTO para representar un error de interacción"""
    error_id: uuid.UUID
    tenant_id: uuid.UUID
    error_type: str
    details: Dict[str, Any]
    timestamp: str
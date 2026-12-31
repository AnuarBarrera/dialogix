from dataclasses import dataclass
from typing import Dict, Any, Optional

@dataclass
class CreateRuleCommand:
    rule_id: str
    conditions: Dict[str, Any]
    actions: Dict[str, Any]
    priority: int
    tenant_id: str

@dataclass
class UpdateRuleCommand:
    rule_id: str
    conditions: Dict[str, Any]
    actions: Dict[str, Any]
    priority: int
    active: bool

@dataclass
class ActivateRuleCommand:
    rule_id: str

@dataclass
class DeactivateRuleCommand:
    rule_id: str

@dataclass
class CreateEscalationCaseCommand:
    case_id: str
    conversation_id: str
    reason: str
    tenant_id: str

@dataclass
class AssignAgentCommand:
    case_id: str
    agent_id: str

@dataclass
class ResolveCaseCommand:
    case_id: str

@dataclass
class ReassignCaseCommand:
    case_id: str
    new_agent_id: str

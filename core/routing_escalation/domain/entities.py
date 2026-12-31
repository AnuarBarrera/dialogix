import uuid
from datetime import datetime
from typing import List, Optional

from core.routing_escalation.domain.value_objects import (
    RoutingCondition, RuleAction, RulePriority, EscalationReason, CaseStatus,
    ConditionOperator, ActionType, EscalationRuleType, EscalationOperation
)

class RoutingRule:
    def __init__(self, rule_id: uuid.UUID, conditions: List[RoutingCondition], actions: List[RuleAction], priority: RulePriority, active: bool, tenant_id: uuid.UUID):
        self.rule_id = rule_id
        self.conditions = conditions
        self.actions = actions
        self.priority = priority
        self.active = active
        self.tenant_id = tenant_id

    def evaluate(self, data: dict) -> bool:
        # Lógica para evaluar las condiciones
        # Esto es una simplificación, la lógica real puede ser más compleja
        for condition in self.conditions:
            if condition.field not in data:
                return False
            # Aquí iría la lógica de cada operador
        return True

    def activate(self):
        self.active = True

    def deactivate(self):
        self.active = False

class EscalationCase:
    def __init__(self, case_id: uuid.UUID, conversation_id: uuid.UUID, reason: EscalationReason, tenant_id: uuid.UUID, created_at: datetime, status: CaseStatus = CaseStatus.OPEN, assigned_agent_id: uuid.UUID = None):
        self.case_id = case_id
        self.conversation_id = conversation_id
        self.reason = reason
        self.tenant_id = tenant_id
        self.created_at = created_at
        self.status = status
        self.assigned_agent_id = assigned_agent_id

    def assign_agent(self, agent_id: uuid.UUID):
        if self.status != CaseStatus.OPEN:
            raise ValueError("Case is not open for assignment")
        self.assigned_agent_id = agent_id
        self.status = CaseStatus.ASSIGNED

    def resolve(self):
        if self.status not in [CaseStatus.OPEN, CaseStatus.ASSIGNED]:
            raise ValueError("Case is not active")
        self.status = CaseStatus.RESOLVED

    def close(self):
        self.status = CaseStatus.CLOSED

# Nuevas entidades para las reglas de escalación

class EscalationRule:
    def __init__(self, rule_id: uuid.UUID, tenant_id: uuid.UUID, rule_type: EscalationRuleType, 
                 message_reason: Optional[str], conditions: dict, action_type: EscalationOperation,
                 priority: RulePriority, active: bool,
                 forward_email: Optional[str] = None, reply_template: Optional[str] = None):
        self.rule_id = rule_id
        self.tenant_id = tenant_id
        self.rule_type = rule_type
        self.message_reason = message_reason
        self.conditions = conditions
        self.action_type = action_type
        self.priority = priority
        self.active = active
        self.forward_email = forward_email
        self.reply_template = reply_template
        self.created_at = datetime.now()
        self.updated_at = datetime.now()

class EscalationLog:
    def __init__(self, log_id: uuid.UUID, tenant_id: uuid.UUID, message_id: uuid.UUID, 
                 rule_applied: EscalationRule, action_taken: str, timestamp: datetime, details: dict):
        self.log_id = log_id
        self.tenant_id = tenant_id
        self.message_id = message_id
        self.rule_applied = rule_applied
        self.action_taken = action_taken
        self.timestamp = timestamp
        self.details = details
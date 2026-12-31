from core.routing_escalation.domain.entities import RoutingRule, EscalationCase
from core.routing_escalation.domain.value_objects import RoutingCondition, RuleAction, RulePriority, EscalationReason
from typing import List, Optional, Dict, Any

class RoutingRuleAggregate:
    def __init__(self, routing_rule: RoutingRule):
        self._routing_rule = routing_rule

    @property
    def routing_rule(self) -> RoutingRule:
        return self._routing_rule

    def create_rule(self, conditions: Dict[str, Any], actions: Dict[str, Any], priority: int, tenant_id: str):
        # Regla de negocio: Condiciones deben ser evaluables, Acciones deben ser ejecutables
        if not self._routing_rule.validate_conditions():
            raise ValueError("Invalid rule conditions or actions.")
        # Regla de negocio: No puede haber reglas contradictorias activas
        # Esto implicaría un servicio de dominio para verificar conflictos
        print(f"Creando regla de enrutamiento {self._routing_rule.rule_id}...")

    def update_rule(self, new_conditions: Dict[str, Any], new_actions: Dict[str, Any], new_priority: int, new_active_status: bool):
        self._routing_rule.conditions = new_conditions
        self._routing_rule.actions = new_actions
        self._routing_rule.priority = new_priority
        self._routing_rule.active = new_active_status
        print(f"Actualizando regla de enrutamiento {self._routing_rule.rule_id}...")

    def activate_rule(self):
        self._routing_rule.active = True
        print(f"Activando regla {self._routing_rule.rule_id}.")

    def deactivate_rule(self):
        self._routing_rule.active = False
        print(f"Desactivando regla {self._routing_rule.rule_id}.")

class EscalationCaseAggregate:
    def __init__(self, escalation_case: EscalationCase):
        self._escalation_case = escalation_case

    @property
    def escalation_case(self) -> EscalationCase:
        return self._escalation_case

    def create_escalation_case(self, conversation_id: str, reason: EscalationReason, tenant_id: str):
        # Regla de negocio: Caso debe tener razón de escalación válida
        print(f"Creando caso de escalación para conversación {conversation_id} por razón: {reason.description}")
        # Regla de negocio: Solo un caso activo por conversación
        # Esto implicaría un servicio de dominio para verificar casos existentes

    def assign_agent(self, agent_id: str):
        # Regla de negocio: Agente asignado debe estar disponible
        self._escalation_case.assign(agent_id)
        print(f"Asignando caso {self._escalation_case.case_id} a agente {agent_id}.")

    def resolve_case(self):
        self._escalation_case.resolve()
        # Regla de negocio: Medir tiempo de resolución por tipo de caso
        print(f"Resolviendo caso {self._escalation_case.case_id}.")

    def reassign_case(self, new_agent_id: str):
        print(f"Reasignando caso {self._escalation_case.case_id} a {new_agent_id}.")
        self._escalation_case.assign(new_agent_id)

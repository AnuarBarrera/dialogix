import uuid
from abc import ABC, abstractmethod
from typing import List, Optional

from core.routing_escalation.domain.entities import RoutingRule, EscalationCase, EscalationRule, EscalationLog

class RoutingRuleRepository(ABC):
    @abstractmethod
    def save(self, rule: RoutingRule) -> None:
        pass

    @abstractmethod
    def find_by_id(self, rule_id: uuid.UUID) -> Optional[RoutingRule]:
        pass

    @abstractmethod
    def find_by_tenant_id(self, tenant_id: uuid.UUID) -> List[RoutingRule]:
        pass

    @abstractmethod
    def find_active_rules_by_tenant(self, tenant_id: uuid.UUID) -> List[RoutingRule]:
        pass

    @abstractmethod
    def delete(self, rule_id: uuid.UUID) -> None:
        pass

class EscalationCaseRepository(ABC):
    @abstractmethod
    def save(self, case: EscalationCase) -> None:
        pass

    @abstractmethod
    def find_by_id(self, case_id: uuid.UUID) -> Optional[EscalationCase]:
        pass

    @abstractmethod
    def find_by_conversation_id(self, conversation_id: uuid.UUID) -> Optional[EscalationCase]:
        pass

# Nuevas interfaces de repositorios para las reglas de escalación

class EscalationRuleRepository(ABC):
    @abstractmethod
    def save(self, rule: EscalationRule) -> None:
        pass

    @abstractmethod
    def find_by_id(self, rule_id: uuid.UUID) -> Optional[EscalationRule]:
        pass

    @abstractmethod
    def find_by_tenant_id(self, tenant_id: uuid.UUID) -> List[EscalationRule]:
        pass

    @abstractmethod
    def delete(self, rule_id: uuid.UUID) -> None:
        pass

class EscalationLogRepository(ABC):
    @abstractmethod
    def save(self, log: EscalationLog) -> None:
        pass
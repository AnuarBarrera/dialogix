import uuid
from typing import List, Optional
from datetime import datetime, UTC

from core.routing_escalation.domain.entities import EscalationRule, EscalationLog, EscalationCase
from core.routing_escalation.domain.repositories import (
    EscalationRuleRepository as EscalationRuleRepositoryInterface,
    EscalationLogRepository as EscalationLogRepositoryInterface,
    EscalationCaseRepository as EscalationCaseRepositoryInterface
)
from core.routing_escalation.infrastructure.models import (
    EscalationRuleModel, EscalationLogModel, EscalationCaseModel
)
from core.routing_escalation.domain.value_objects import (
    EscalationRuleType, EscalationOperation, EscalationReason, CaseStatus, RulePriority
)

class DjangoEscalationRuleRepository(EscalationRuleRepositoryInterface):
    def save(self, rule: EscalationRule) -> None:
        rule_model, created = EscalationRuleModel.objects.update_or_create(
            id=rule.rule_id,
            defaults={
                'tenant_id': rule.tenant_id,
                'rule_type': rule.rule_type.value,
                'message_reason': rule.message_reason,
                'conditions': rule.conditions,
                'action_type': rule.action_type.value,
                'forward_email': rule.forward_email,
                'reply_template': rule.reply_template,
                'priority': rule.priority.level,
                'active': rule.active,
            }
        )

    def find_by_id(self, rule_id: uuid.UUID) -> Optional[EscalationRule]:
        try:
            rule_model = EscalationRuleModel.objects.get(id=rule_id)
            return self._to_domain_entity(rule_model)
        except EscalationRuleModel.DoesNotExist:
            return None

    def find_by_tenant_id(self, tenant_id: uuid.UUID) -> List[EscalationRule]:
        rule_models = EscalationRuleModel.objects.filter(tenant_id=tenant_id)
        return [self._to_domain_entity(rm) for rm in rule_models]

    def delete(self, rule_id: uuid.UUID) -> None:
        EscalationRuleModel.objects.filter(id=rule_id).delete()

    def _to_domain_entity(self, rule_model: EscalationRuleModel) -> EscalationRule:
        return EscalationRule(
            rule_id=rule_model.id,
            tenant_id=rule_model.tenant_id,
            rule_type=EscalationRuleType(rule_model.rule_type),
            message_reason=rule_model.message_reason,
            conditions=rule_model.conditions,
            action_type=EscalationOperation(rule_model.action_type),
            forward_email=rule_model.forward_email,
            reply_template=rule_model.reply_template,
            priority=RulePriority(rule_model.priority),
            active=rule_model.active
        )

class DjangoEscalationCaseRepository(EscalationCaseRepositoryInterface):
    def save(self, case: EscalationCase) -> None:
        case_model, created = EscalationCaseModel.objects.update_or_create(
            id=case.case_id,
            defaults={
                'tenant_id': case.tenant_id,
                'conversation_id': case.conversation_id,
                'reason': case.reason.value,
                'status': case.status.value,
                'assigned_agent_id': case.assigned_agent_id,
            }
        )

    def find_by_id(self, case_id: uuid.UUID) -> Optional[EscalationCase]:
        try:
            case_model = EscalationCaseModel.objects.get(id=case_id)
            return self._to_domain_entity(case_model)
        except EscalationCaseModel.DoesNotExist:
            return None

    def find_by_conversation_id(self, conversation_id: uuid.UUID) -> Optional[EscalationCase]:
        try:
            case_model = EscalationCaseModel.objects.get(conversation_id=conversation_id)
            return self._to_domain_entity(case_model)
        except EscalationCaseModel.DoesNotExist:
            return None

    def find_open_cases_for_tenant(self, tenant_id: uuid.UUID) -> List[EscalationCase]:
        case_models = EscalationCaseModel.objects.filter(
            tenant_id=tenant_id,
            status=CaseStatus.OPEN.value
        )
        return [self._to_domain_entity(cm) for cm in case_models]

    def _to_domain_entity(self, case_model: EscalationCaseModel) -> EscalationCase:
        return EscalationCase(
            case_id=case_model.id,
            tenant_id=case_model.tenant_id,
            conversation_id=case_model.conversation_id,
            reason=EscalationReason(case_model.reason),
            status=CaseStatus(case_model.status),
            assigned_agent_id=case_model.assigned_agent_id,
            created_at=case_model.created_at
        )

class DjangoEscalationLogRepository(EscalationLogRepositoryInterface):
    def save(self, log: EscalationLog) -> None:
        log_model = EscalationLogModel(
            id=log.log_id,
            tenant_id=log.tenant_id,
            message_id=log.message_id,
            rule_applied_id=log.rule_applied.rule_id,
            action_taken=log.action_taken,
            details=log.details
        )
        log_model.save()
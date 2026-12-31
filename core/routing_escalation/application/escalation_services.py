import uuid
from datetime import datetime, UTC
from typing import List, Optional

from core.routing_escalation.domain.entities import EscalationRule, EscalationLog
from core.routing_escalation.domain.repositories import (
    EscalationRuleRepository, EscalationLogRepository
)
from core.routing_escalation.application.dtos import (
    CreateEscalationRuleCommand, UpdateEscalationRuleCommand, DeleteEscalationRuleCommand,
    EscalationRuleDTO, EscalationLogDTO
)
from core.tenant_management.domain.repositories import TenantRepository, ErrorInteractionRepository
from core.tenant_management.domain.entities import Tenant, ErrorInteraction
from core.routing_escalation.domain.value_objects import EscalationRuleType, EscalationOperation, RulePriority

class EscalationApplicationService:
    def __init__(self, rule_repository: EscalationRuleRepository, 
                 log_repository: EscalationLogRepository, 
                 tenant_repository: TenantRepository,
                 error_repository: ErrorInteractionRepository):
        self.rule_repository = rule_repository
        self.log_repository = log_repository
        self.tenant_repository = tenant_repository
        self.error_repository = error_repository

    def create_escalation_rule(self, command: CreateEscalationRuleCommand) -> EscalationRuleDTO:
        action_type = None
        forward_email = None
        reply_template = None
        if command.actions:
            first_action = command.actions[0]
            action_type = EscalationOperation(first_action['action_type'])
            if 'params' in first_action:
                params = first_action['params']
                forward_email = params.get('email')
                reply_template = params.get('template')

        rule = EscalationRule(
            rule_id=uuid.uuid4(),
            tenant_id=command.tenant_id,
            rule_type=EscalationRuleType(command.rule_type),
            message_reason=command.message_reason,
            conditions=command.conditions,
            action_type=action_type,
            forward_email=forward_email,
            reply_template=reply_template,
            priority=RulePriority(command.priority),
            active=True # Default active to True
        )
        self.rule_repository.save(rule)
        return self._to_rule_dto(rule)

    def update_escalation_rule(self, command: UpdateEscalationRuleCommand) -> EscalationRuleDTO:
        rule = self.rule_repository.find_by_id(command.rule_id)
        if not rule:
            raise ValueError("Escalation rule not found")
        
        action_type = None
        forward_email = None
        reply_template = None
        if command.actions:
            first_action = command.actions[0]
            action_type = EscalationOperation(first_action['action_type'])
            if 'params' in first_action:
                params = first_action['params']
                forward_email = params.get('email')
                reply_template = params.get('template')

        rule.rule_type = EscalationRuleType(command.rule_type)
        rule.message_reason = command.message_reason
        rule.conditions = command.conditions
        rule.action_type = action_type
        rule.forward_email = forward_email
        rule.reply_template = reply_template
        rule.priority = RulePriority(command.priority)
        rule.active = command.active
        
        self.rule_repository.save(rule)
        return self._to_rule_dto(rule)

    def get_escalation_rule(self, rule_id: uuid.UUID) -> Optional[EscalationRuleDTO]:
        rule = self.rule_repository.find_by_id(rule_id)
        return self._to_rule_dto(rule) if rule else None

    def list_escalation_rules_for_tenant(self, tenant_id: uuid.UUID) -> List[EscalationRule]:
        rules = self.rule_repository.find_by_tenant_id(tenant_id)
        return rules

    def delete_escalation_rule(self, command: DeleteEscalationRuleCommand) -> None:
        rule = self.rule_repository.find_by_id(command.rule_id)
        if not rule or rule.tenant_id != command.tenant_id:
            raise ValueError("Escalation rule not found or does not belong to tenant")
        
        self.rule_repository.delete(command.rule_id)

    def can_perform_interaction(self, tenant_id: uuid.UUID) -> bool:
        from core.tenant_management.application.services import TenantApplicationService
        from core.tenant_management.infrastructure.repositories import DjangoTenantRepository, DjangoUsageRecordRepository
        
        tenant_repo = DjangoTenantRepository()
        usage_repo = DjangoUsageRecordRepository()
        tenant_service = TenantApplicationService(tenant_repo)
        
        try:
            return tenant_service.can_perform_interaction(tenant_id)
        except Exception:
            return False

    def log_escalation_action(self, tenant_id: uuid.UUID, message_id: uuid.UUID, 
                              rule_applied: EscalationRule, action_taken: str, details: dict) -> None:
        log = EscalationLog(
            log_id=uuid.uuid4(),
            tenant_id=tenant_id,
            message_id=message_id,
            rule_applied=rule_applied,
            action_taken=action_taken,
            timestamp=datetime.now(UTC),
            details=details
        )
        self.log_repository.save(log)

    def log_error(self, tenant_id: uuid.UUID, error_type: str, details: dict) -> None:
        error = ErrorInteraction(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            error_type=error_type,
            details=details,
            timestamp=datetime.now(UTC)
        )
        self.error_repository.save(error)

    def _to_rule_dto(self, rule: EscalationRule) -> EscalationRuleDTO:
        # Create actions list
        actions_list = []
        if rule.action_type:
            action_dict = {'action_type': rule.action_type.value, 'params': {}}
            if rule.forward_email:
                action_dict['params']['email'] = rule.forward_email
            if rule.reply_template:
                action_dict['params']['template'] = rule.reply_template
            actions_list.append(action_dict)
        
        return EscalationRuleDTO(
            rule_id=rule.rule_id,
            tenant_id=rule.tenant_id,
            rule_type=rule.rule_type.value,
            message_reason=rule.message_reason,
            conditions=rule.conditions,
            actions=actions_list,
            action_type=rule.action_type.value,
            forward_email=rule.forward_email,
            reply_template=rule.reply_template,
            created_at=rule.created_at.isoformat(),
            updated_at=rule.updated_at.isoformat(),
            priority=rule.priority.level,
            active=rule.active
        )
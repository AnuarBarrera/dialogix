import uuid
from datetime import datetime, UTC
from typing import List, Optional

from core.routing_escalation.domain.entities import EscalationRule, EscalationCase
from core.routing_escalation.domain.repositories import (
    RoutingRuleRepository, EscalationCaseRepository
)
from core.routing_escalation.application.dtos import (
    CreateEscalationRuleCommand, CreateEscalationCaseCommand, RoutingRuleDTO, EscalationCaseDTO,
    UpdateEscalationRuleCommand
)
from core.routing_escalation.domain.value_objects import EscalationRuleType, EscalationOperation, RulePriority

class RoutingApplicationService:
    def __init__(self, rule_repository: RoutingRuleRepository, case_repository: EscalationCaseRepository):
        self.rule_repository = rule_repository
        self.case_repository = case_repository

    def create_rule(self, command: CreateEscalationRuleCommand) -> RoutingRuleDTO:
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
            active=True
        )
        self.rule_repository.save(rule)
        return self._to_rule_dto(rule)

    def get_rule(self, rule_id: uuid.UUID) -> Optional[RoutingRuleDTO]:
        rule = self.rule_repository.find_by_id(rule_id)
        return self._to_rule_dto(rule) if rule else None

    def list_rules_for_tenant(self, tenant_id: uuid.UUID) -> List[RoutingRuleDTO]:
        rules = self.rule_repository.find_by_tenant_id(tenant_id)
        return [self._to_rule_dto(rule) for rule in rules]

    def update_rule(self, command: UpdateEscalationRuleCommand) -> RoutingRuleDTO:
        rule = self.rule_repository.find_by_id(command.rule_id)
        if not rule:
            raise ValueError("Rule not found")
        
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

    def delete_rule(self, rule_id: uuid.UUID) -> None:
        self.rule_repository.delete(rule_id)

    def create_escalation_case(self, command: CreateEscalationCaseCommand) -> EscalationCaseDTO:
        case = EscalationCase(
            case_id=uuid.uuid4(),
            tenant_id=command.tenant_id,
            conversation_id=command.conversation_id,
            reason=command.reason,
            created_at=datetime.now(UTC)
        )
        self.case_repository.save(case)
        return self._to_case_dto(case)

    def _to_rule_dto(self, rule: EscalationRule) -> RoutingRuleDTO:
        actions_list = []
        if rule.action_type:
            action_dict = {'action_type': rule.action_type.value, 'params': {}}
            if rule.forward_email:
                action_dict['params']['email'] = rule.forward_email
            if rule.reply_template:
                action_dict['params']['template'] = rule.reply_template
            actions_list.append(action_dict)

        return RoutingRuleDTO(
            rule_id=rule.rule_id,
            tenant_id=rule.tenant_id,
            rule_type=rule.rule_type.value,
            conditions=rule.conditions, # conditions is a dict in EscalationRule
            actions=actions_list,
            priority=rule.priority.level,
            active=rule.active
        )

    def _to_case_dto(self, case: EscalationCase) -> EscalationCaseDTO:
        return EscalationCaseDTO(
            case_id=case.case_id,
            tenant_id=case.tenant_id,
            conversation_id=case.conversation_id,
            reason=case.reason.value,
            status=case.status.value,
            assigned_agent_id=case.assigned_agent_id,
            created_at=case.created_at.isoformat()
        )
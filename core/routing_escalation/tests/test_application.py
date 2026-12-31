import uuid
import pytest
from datetime import datetime

from core.routing_escalation.domain.entities import RoutingRule, EscalationCase
from core.routing_escalation.domain.value_objects import (
    RoutingCondition, RuleAction, RulePriority, EscalationReason, CaseStatus,
    ConditionOperator, ActionType
)
from core.routing_escalation.application.dtos import (
    CreateEscalationRuleCommand, CreateEscalationCaseCommand, RoutingRuleDTO
)
from core.routing_escalation.application.services import RoutingApplicationService
from core.routing_escalation.infrastructure.repositories import (
    DjangoEscalationRuleRepository, DjangoEscalationCaseRepository
)


@pytest.fixture
def in_memory_rule_repository():
    return DjangoEscalationRuleRepository()

@pytest.fixture
def in_memory_case_repository():
    return DjangoEscalationCaseRepository()

@pytest.fixture
def routing_service(in_memory_rule_repository, in_memory_case_repository):
    return RoutingApplicationService(in_memory_rule_repository, in_memory_case_repository)

@pytest.mark.django_db
def test_create_routing_rule(routing_service):
    tenant_id = uuid.uuid4()
    command = CreateEscalationRuleCommand(
        tenant_id=tenant_id,
        rule_type="domain",
        message_reason=None,
        conditions={"domain": "example.com"},
        actions=[{"action_type": "forward", "params": {"email": "support@example.com"}}]
    )

    rule_dto = routing_service.create_rule(command)

    assert rule_dto.tenant_id == tenant_id
    assert rule_dto.rule_type == "domain"
    assert rule_dto.conditions == {"domain": "example.com"}
    assert rule_dto.actions == [{"action_type": "forward", "params": {"email": "support@example.com"}}]

@pytest.mark.django_db
def test_create_escalation_case(routing_service):
    tenant_id = uuid.uuid4()
    conversation_id = uuid.uuid4()
    command = CreateEscalationCaseCommand(
        tenant_id=tenant_id,
        conversation_id=conversation_id,
        reason=EscalationReason.LOW_CONFIDENCE
    )

    case_dto = routing_service.create_escalation_case(command)

    assert case_dto.tenant_id == tenant_id
    assert case_dto.conversation_id == conversation_id
    assert case_dto.reason == EscalationReason.LOW_CONFIDENCE.value
    assert case_dto.status == CaseStatus.OPEN.value

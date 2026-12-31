import uuid
from datetime import datetime
from unittest.mock import Mock, patch
import pytest

from core.routing_escalation.application.escalation_services import EscalationApplicationService
from core.routing_escalation.application.dtos import CreateEscalationRuleCommand
from core.routing_escalation.domain.entities import EscalationRule
from core.routing_escalation.domain.value_objects import EscalationRuleType, EscalationOperation, RulePriority

class TestEscalationApplicationService:
    """Pruebas para el servicio de aplicación de escalamiento"""

    @pytest.fixture
    def mock_rule_repository(self):
        return Mock()

    @pytest.fixture
    def mock_log_repository(self):
        return Mock()

    @pytest.fixture
    def mock_tenant_repository(self):
        return Mock()

    @pytest.fixture
    def mock_error_repository(self):
        return Mock()

    @pytest.fixture
    def escalation_service(self, mock_rule_repository, mock_log_repository, mock_tenant_repository, mock_error_repository):
        return EscalationApplicationService(
            rule_repository=mock_rule_repository,
            log_repository=mock_log_repository,
            tenant_repository=mock_tenant_repository,
            error_repository=mock_error_repository
        )

    def test_create_escalation_rule(self, escalation_service, mock_rule_repository):
        """Prueba para crear una regla de escalación"""
        # Arrange
        tenant_id = uuid.uuid4()
        command = CreateEscalationRuleCommand(
            tenant_id=tenant_id,
            rule_type='domain',
            message_reason=None,
            conditions={'domains': ['example.com']},
            actions=[{'action_type': 'forward', 'params': {'email': 'support@example.com'}}],
            priority=10
        )

        # Act
        result = escalation_service.create_escalation_rule(command)

        # Assert
        assert result is not None
        assert result.tenant_id == tenant_id
        assert result.rule_type == 'domain'
        assert result.actions == [{'action_type': 'forward', 'params': {'email': 'support@example.com'}}]
        assert result.priority == 10
        mock_rule_repository.save.assert_called_once()

    def test_get_escalation_rule(self, escalation_service, mock_rule_repository):
        """Prueba para obtener una regla de escalación"""
        # Arrange
        rule_id = uuid.uuid4()
        tenant_id = uuid.uuid4()
        rule = EscalationRule(
            rule_id=rule_id,
            tenant_id=tenant_id,
            rule_type=EscalationRuleType.DOMAIN,
            message_reason=None,
            conditions={'domains': ['example.com']},
            action_type=EscalationOperation.FORWARD,
            forward_email='support@example.com',
            priority=RulePriority(50),  # Add priority as RulePriority object
            active=True   # Add active
        )
        mock_rule_repository.find_by_id.return_value = rule

        # Act
        result = escalation_service.get_escalation_rule(rule_id)

        # Assert
        assert result is not None
        assert result.rule_id == rule_id
        assert result.tenant_id == tenant_id
        mock_rule_repository.find_by_id.assert_called_once_with(rule_id)

    def test_list_escalation_rules_for_tenant(self, escalation_service, mock_rule_repository):
        """Prueba para listar reglas de escalación por tenant"""
        # Arrange
        tenant_id = uuid.uuid4()
        rule1 = EscalationRule(
            rule_id=uuid.uuid4(),
            tenant_id=tenant_id,
            rule_type=EscalationRuleType.DOMAIN,
            message_reason=None,
            conditions={'domains': ['example.com']},
            action_type=EscalationOperation.FORWARD,
            forward_email='support@example.com',
            priority=RulePriority(50),  # Add priority as RulePriority object
            active=True   # Add active
        )
        rule2 = EscalationRule(
            rule_id=uuid.uuid4(),
            tenant_id=tenant_id,
            rule_type=EscalationRuleType.USER,
            message_reason=None,
            conditions={'users': ['user@example.com']},
            action_type=EscalationOperation.RESPOND,
            reply_template='Hello',
            priority=RulePriority(75),  # Add priority as RulePriority object
            active=False  # Add active
        )
        mock_rule_repository.find_by_tenant_id.return_value = [rule1, rule2]

        # Act
        result = escalation_service.list_escalation_rules_for_tenant(tenant_id)

        # Assert
        assert len(result) == 2
        assert result[0].tenant_id == tenant_id
        assert result[1].tenant_id == tenant_id
        mock_rule_repository.find_by_tenant_id.assert_called_once_with(tenant_id)

    def test_can_perform_interaction(self, escalation_service, mock_tenant_repository):
        """Prueba para verificar si un tenant puede realizar una interacción"""
        # Arrange
        tenant_id = uuid.uuid4()
        mock_tenant_repository.find_by_id.return_value = Mock()

        # Act
        with patch('core.tenant_management.application.services.TenantApplicationService.can_perform_interaction', return_value=True):
            result = escalation_service.can_perform_interaction(tenant_id)

        # Assert
        assert result is True

    def test_log_error(self, escalation_service, mock_error_repository):
        """Prueba para registrar un error de interacción"""
        # Arrange
        tenant_id = uuid.uuid4()
        error_type = "limit_exceeded"
        details = {"message_id": str(uuid.uuid4()), "reason": "Interaction limit exceeded"}

        # Act
        escalation_service.log_error(tenant_id, error_type, details)

        # Assert
        mock_error_repository.save.assert_called_once()
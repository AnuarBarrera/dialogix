import pytest
import uuid
from unittest.mock import Mock, MagicMock
from core.routing_escalation.application.message_processing_service import MessageProcessingService
from core.routing_escalation.domain.entities import EscalationRule
from core.routing_escalation.domain.value_objects import EscalationRuleType, EscalationOperation, RulePriority


class TestPostIAEscalation:
    """
    Tests para las nuevas funcionalidades de escalación post-IA
    """

    def setup_method(self):
        """Setup común para todos los tests"""
        self.escalation_service = Mock()
        self.channel_service = Mock()
        self.tenant_service = Mock()
        self.error_repository = Mock()
        
        self.service = MessageProcessingService(
            escalation_service=self.escalation_service,
            channel_service=self.channel_service,
            tenant_service=self.tenant_service,
            error_repository=self.error_repository
        )

    def test_should_escalate_with_ai_matches_keyword_in_intent(self):
        """
        Test que verifica que _should_escalate_with_ai encuentra keywords en el campo 'intent' del análisis IA
        """
        # Arrange
        rule = EscalationRule(
            rule_id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            rule_type=EscalationRuleType.MESSAGE_REASON,
            message_reason=None,
            conditions=[{'field': 'message_text', 'value': 'sales', 'operator': 'contains'}],
            action_type=EscalationOperation.FORWARD,
            priority=RulePriority(level=90),
            active=True
        )
        
        ai_analysis = {
            'intent': 'sales_inquiry',
            'entities': {'product': 'producto'},
            'confidence': 0.9,
            'provider': 'gemini'
        }
        
        message_data = {'message_id': str(uuid.uuid4())}
        
        # Act
        result = self.service._should_escalate_with_ai(message_data, rule, ai_analysis)
        
        # Assert
        assert result is True

    def test_should_escalate_with_ai_matches_keyword_in_reason(self):
        """
        Test que verifica que _should_escalate_with_ai encuentra keywords en el campo 'reason' del análisis IA
        """
        # Arrange
        rule = EscalationRule(
            rule_id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            rule_type=EscalationRuleType.MESSAGE_REASON,
            message_reason=None,
            conditions=[{'field': 'message_text', 'value': 'support', 'operator': 'contains'}],
            action_type=EscalationOperation.FORWARD,
            priority=RulePriority(level=90),
            active=True
        )
        
        ai_analysis = {
            'reason': 'customer_support_request',
            'confidence': 0.8,
            'provider': 'gemini'
        }
        
        message_data = {'message_id': str(uuid.uuid4())}
        
        # Act
        result = self.service._should_escalate_with_ai(message_data, rule, ai_analysis)
        
        # Assert
        assert result is True

    def test_should_escalate_with_ai_no_match(self):
        """
        Test que verifica que _should_escalate_with_ai devuelve False cuando no hay coincidencias
        """
        # Arrange
        rule = EscalationRule(
            rule_id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            rule_type=EscalationRuleType.MESSAGE_REASON,
            message_reason=None,
            conditions=[{'field': 'message_text', 'value': 'billing', 'operator': 'contains'}],
            action_type=EscalationOperation.FORWARD,
            priority=RulePriority(level=90),
            active=True
        )
        
        ai_analysis = {
            'intent': 'sales_inquiry',
            'entities': {'product': 'producto'},
            'confidence': 0.9,
            'provider': 'gemini'
        }
        
        message_data = {'message_id': str(uuid.uuid4())}
        
        # Act
        result = self.service._should_escalate_with_ai(message_data, rule, ai_analysis)
        
        # Assert
        assert result is False

    def test_should_escalate_with_ai_handles_nested_result(self):
        """
        Test que verifica que _should_escalate_with_ai maneja análisis IA con resultado anidado
        """
        # Arrange
        rule = EscalationRule(
            rule_id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            rule_type=EscalationRuleType.MESSAGE_REASON,
            message_reason=None,
            conditions=[{'field': 'message_text', 'value': 'complaint', 'operator': 'contains'}],
            action_type=EscalationOperation.FORWARD,
            priority=RulePriority(level=90),
            active=True
        )
        
        ai_analysis = {
            'result': {
                'category': 'customer_complaint',
                'confidence': 0.95
            },
            'provider': 'gemini'
        }
        
        message_data = {'message_id': str(uuid.uuid4())}
        
        # Act
        result = self.service._should_escalate_with_ai(message_data, rule, ai_analysis)
        
        # Assert
        assert result is True

    def test_process_incoming_message_post_ia_applies_rule(self):
        """
        Test que verifica que process_incoming_message_post_ia aplica reglas correctamente
        """
        # Arrange
        tenant_id = uuid.uuid4()
        message_id = str(uuid.uuid4())
        
        rule = EscalationRule(
            rule_id=uuid.uuid4(),
            tenant_id=tenant_id,
            rule_type=EscalationRuleType.MESSAGE_REASON,
            message_reason=None,
            conditions=[{'field': 'message_text', 'value': 'sales', 'operator': 'contains'}],
            action_type=EscalationOperation.FORWARD,
            priority=RulePriority(level=90),
            active=True
        )
        
        # Mock escalation service
        self.escalation_service.list_escalation_rules_for_tenant.return_value = [rule]
        self.escalation_service.log_escalation_action = Mock()
        
        # Mock para _execute_escalation_action
        self.service._execute_escalation_action = Mock()
        self.service._mark_conversation_as_escalated = Mock()
        
        message_data = {
            'message_id': message_id,
            'tenant_id': str(tenant_id),
            'ai_analysis': {
                'intent': 'sales_inquiry',
                'confidence': 0.9
            }
        }
        
        customer_id = uuid.uuid4()
        
        # Act
        result = self.service.process_incoming_message_post_ia(message_data, customer_id)
        
        # Assert
        assert result == "forward"
        self.service._execute_escalation_action.assert_called_once()
        self.escalation_service.log_escalation_action.assert_called_once()

    def test_process_incoming_message_pre_ia_filters_correct_rules(self):
        """
        Test que verifica que process_incoming_message_pre_ia solo procesa reglas de domain y user
        """
        # Arrange
        tenant_id = uuid.uuid4()
        
        domain_rule = EscalationRule(
            rule_id=uuid.uuid4(),
            tenant_id=tenant_id,
            rule_type=EscalationRuleType.DOMAIN,
            message_reason=None,
            conditions=[{'field': 'sender_email', 'value': '@test.com', 'operator': 'contains'}],
            action_type=EscalationOperation.FORWARD,
            priority=RulePriority(level=90),
            active=True
        )
        
        message_reason_rule = EscalationRule(
            rule_id=uuid.uuid4(),
            tenant_id=tenant_id,
            rule_type=EscalationRuleType.MESSAGE_REASON,
            message_reason=None,
            conditions=[{'field': 'message_text', 'value': 'sales', 'operator': 'contains'}],
            action_type=EscalationOperation.FORWARD,
            priority=RulePriority(level=90),
            active=True
        )
        
        # Mock escalation service para retornar ambas reglas
        self.escalation_service.list_escalation_rules_for_tenant.return_value = [domain_rule, message_reason_rule]
        self.escalation_service.can_perform_interaction.return_value = True
        self.tenant_service.record_interaction = Mock()
        
        # Mock métodos internos
        self.service._is_user_or_notification = Mock(return_value=False)
        self.service._is_already_processed = Mock(return_value=False)
        self.service._should_escalate = Mock(return_value=False)  # Domain rule no coincide
        
        message_data = {
            'message_id': str(uuid.uuid4()),
            'tenant_id': str(tenant_id),
            'sender_email': 'test@example.com'
        }
        
        customer_id = uuid.uuid4()
        
        # Act
        result = self.service.process_incoming_message_pre_ia(message_data, customer_id)
        
        # Assert
        assert result == "no_action"
        # Verificar que _should_escalate se llamó solo una vez (para domain_rule, no para message_reason_rule)
        self.service._should_escalate.assert_called_once_with(message_data, domain_rule)

    def test_should_escalate_with_ai_inactive_rule_returns_false(self):
        """
        Test que verifica que reglas inactivas no se aplican
        """
        # Arrange
        rule = EscalationRule(
            rule_id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            rule_type=EscalationRuleType.MESSAGE_REASON,
            message_reason=None,
            conditions=[{'field': 'message_text', 'value': 'sales', 'operator': 'contains'}],
            action_type=EscalationOperation.FORWARD,
            priority=RulePriority(level=90),
            active=False  # Regla inactiva
        )
        
        ai_analysis = {
            'intent': 'sales_inquiry',
            'confidence': 0.9
        }
        
        message_data = {'message_id': str(uuid.uuid4())}
        
        # Act
        result = self.service._should_escalate_with_ai(message_data, rule, ai_analysis)
        
        # Assert
        assert result is False

import uuid
from unittest.mock import patch, MagicMock
import pytest
from django.test import TestCase
from core.shared.models import Saga, SagaStatus
from core.shared.events import (
    MessageAdded, MessageAnalysisCompleted, ResponseGenerated, MessageSentToChannel
)
from core.conversation_management.sagas.message_processing_saga import MessageProcessingSagaOrchestrator

@pytest.mark.django_db
class MessageProcessingSagaTest(TestCase):

    @patch('core.conversation_management.sagas.message_processing_saga.MessageProcessingService')
    @patch('core.conversation_management.sagas.message_processing_saga.TenantApplicationService')
    @patch('core.conversation_management.sagas.message_processing_saga.ChannelApplicationService')
    @patch('core.conversation_management.sagas.message_processing_saga.AIProcessingApplicationService')
    def test_full_message_processing_saga_flow(self, mock_ai_service, mock_channel_service, mock_tenant_service, mock_message_processing_service):
        """
        Verifica el flujo completo de la saga de procesamiento de mensajes.
        """
        # 1. Setup
        # Mock Tenant Service para permitir la interacción
        mock_tenant_instance = mock_tenant_service.return_value
        mock_tenant_instance.can_perform_interaction.return_value = True

        # Mock Message Processing Service to prevent escalation
        mock_message_processing_instance = mock_message_processing_service.return_value
        mock_message_processing_instance.process_incoming_message_pre_ia.return_value = "no_action"
        mock_message_processing_instance.process_incoming_message_post_ia.return_value = "no_action"
        
        orchestrator = MessageProcessingSagaOrchestrator()
        
        # Mock AI Service
        mock_ai_instance = mock_ai_service.return_value
        mock_ai_instance.analyze_message_for_saga = MagicMock()
        mock_ai_instance.generate_response_for_saga = MagicMock()

        # Mock Channel Service
        mock_channel_instance = mock_channel_service.return_value
        mock_channel_instance.send_message_for_saga = MagicMock()

        from django.utils import timezone
        from core.tenant_management.models import TenantModel
        from core.channel_integration.infrastructure.models import CustomerModel

        # Create tenant and customer in the database
        tenant = TenantModel.objects.create(id=uuid.uuid4(), name="Test Tenant")
        customer = CustomerModel.objects.create(id=uuid.uuid4(), tenant_id=tenant.id, name="Test Customer", contact_info=["test@customer.com"])

        # Eventos
        conversation_id = uuid.uuid4()
        start_event = MessageAdded(
            conversation_id=conversation_id,
            message_id=uuid.uuid4(),
            tenant_id=tenant.id,
            customer_id=customer.id,
            channel_id=uuid.uuid4(),
            content="Hello, world!",
            sender="customer",
            timestamp=timezone.now()
        )

        # 2. Act y Assert
        # Paso 1: Iniciar la saga
        orchestrator.handle_new_message(start_event)
        
        # Verificar que el mock de tenant_service fue llamado
        mock_tenant_instance.can_perform_interaction.assert_called_once_with(start_event.tenant_id)

        saga = Saga.objects.get(context__conversation_id=str(conversation_id))
        self.assertEqual(saga.status, SagaStatus.PROCESSING.name)
        mock_ai_instance.analyze_message_for_saga.assert_called_once()

        # Paso 2: Completar análisis de IA
        analysis_event = MessageAnalysisCompleted(
            conversation_id=conversation_id,
            message_id=start_event.message_id,
            analysis_result={"intent": "greeting"},
            confidence_score=0.99,
            customer_id=start_event.customer_id,
            channel_id=start_event.channel_id,
            tenant_id=start_event.tenant_id,
            original_message_content="Hello, world!"
        )
        orchestrator.handle_analysis_completed(analysis_event)
        saga.refresh_from_db()
        self.assertIn("Generating response", saga.context['history'][-1])
        mock_ai_instance.generate_response_for_saga.assert_called_once()

        # Paso 3: Generar respuesta
        response_event = ResponseGenerated(
            conversation_id=conversation_id,
            response_content="Hi there!",
            ai_model_used="mock-gpt-4",
            customer_id=start_event.customer_id,
            channel_id=start_event.channel_id,
            tenant_id=start_event.tenant_id
        )
        orchestrator.handle_response_generated(response_event)
        saga.refresh_from_db()
        self.assertIn("Sending to channel", saga.context['history'][-1])
        mock_channel_instance.send_message_for_saga.assert_called_once()

        # Paso 4: Enviar mensaje al canal
        sent_event = MessageSentToChannel(
            conversation_id=conversation_id,
            message_id=uuid.uuid4(),
            channel_id=start_event.channel_id,
            tenant_id=start_event.tenant_id,
            delivery_status="DELIVERED"
        )
        orchestrator.handle_message_sent(sent_event)
        saga.refresh_from_db()
        self.assertEqual(saga.status, SagaStatus.COMPLETED.name)
        self.assertIn("Saga completed", saga.context['history'][-1])

    @patch('core.conversation_management.sagas.message_processing_saga.MessageProcessingService')
    @patch('core.conversation_management.sagas.message_processing_saga.TenantApplicationService')
    def test_saga_does_not_start_if_limit_exceeded(self, mock_tenant_service, mock_message_processing_service):
        """
        Verifica que la saga no se inicia si el tenant ha excedido su límite de uso.
        """
        # 1. Setup
        # Mock Tenant Service para bloquear la interacción
        mock_tenant_instance = mock_tenant_service.return_value
        mock_tenant_instance.can_perform_interaction.return_value = False

        # Mock Message Processing Service to prevent escalation
        mock_message_processing_instance = mock_message_processing_service.return_value
        mock_message_processing_instance.process_incoming_message_pre_ia.return_value = "no_action"
        mock_message_processing_instance.process_incoming_message_post_ia.return_value = "no_action"

        orchestrator = MessageProcessingSagaOrchestrator()

        from django.utils import timezone
        from core.tenant_management.models import TenantModel
        from core.channel_integration.infrastructure.models import CustomerModel

        # Create tenant and customer in the database
        tenant = TenantModel.objects.create(id=uuid.uuid4(), name="Test Tenant")
        customer = CustomerModel.objects.create(id=uuid.uuid4(), tenant_id=tenant.id, name="Test Customer", contact_info=["test@customer.com"])
        
        conversation_id = uuid.uuid4()
        start_event = MessageAdded(
            conversation_id=conversation_id,
            message_id=uuid.uuid4(),
            tenant_id=tenant.id,
            customer_id=customer.id,
            channel_id=uuid.uuid4(),
            content="This should not be processed",
            sender="customer",
            timestamp=timezone.now()
        )

        # 2. Act
        orchestrator.handle_new_message(start_event)

        # 3. Assert
        # Verificar que el mock de tenant_service fue llamado
        mock_tenant_instance.can_perform_interaction.assert_called_once_with(start_event.tenant_id)
        
        # Verificar que no se creó ninguna saga
        with self.assertRaises(Saga.DoesNotExist):
            Saga.objects.get(context__conversation_id=str(conversation_id))


    @patch('core.conversation_management.sagas.message_processing_saga.AIProcessingApplicationService')
    @patch('core.conversation_management.sagas.message_processing_saga.MessageProcessingService')
    def test_saga_stops_if_escalation_rule_applied(self, mock_message_processing_service, mock_ai_service):
        """
        Verifica que la saga se detiene si el MessageProcessingService indica que se aplicó una regla.
        """
        # 1. Setup
        # Mock MessageProcessingService para devolver acción de escalación (regla aplicada)
        mock_message_processing_service.return_value.process_incoming_message_pre_ia.return_value = "forward"
        
        orchestrator = MessageProcessingSagaOrchestrator()
        # Sobrescribimos la instancia del servicio en el orquestador con nuestro mock
        orchestrator.message_processing_service = mock_message_processing_service.return_value

        mock_ai_instance = mock_ai_service.return_value

        from django.utils import timezone
        conversation_id = uuid.uuid4()
        start_event = MessageAdded(
            conversation_id=conversation_id,
            message_id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            customer_id=uuid.uuid4(),
            channel_id=uuid.uuid4(),
            content="This should be escalated",
            sender="customer",
            timestamp=timezone.now()
        )

        # 2. Act
        orchestrator.handle_new_message(start_event)

        # 3. Assert
        # Verificar que el servicio de procesamiento de mensajes pre-IA fue llamado
        orchestrator.message_processing_service.process_incoming_message_pre_ia.assert_called_once()
        
        # Verificar que el servicio de IA NO fue llamado
        mock_ai_instance.analyze_message_for_saga.assert_not_called()

        # Verificar que no se creó ninguna saga
        with self.assertRaises(Saga.DoesNotExist):
            Saga.objects.get(context__conversation_id=str(conversation_id))


    @patch('core.conversation_management.sagas.message_processing_saga.AIProcessingApplicationService')
    @patch('core.conversation_management.sagas.message_processing_saga.MessageProcessingService')
    @patch('core.conversation_management.sagas.message_processing_saga.TenantApplicationService')
    def test_saga_continues_if_no_escalation_rule_applied(self, mock_tenant_service, mock_message_processing_service, mock_ai_service):
        """
        Verifica que la saga continúa si el MessageProcessingService indica que no se aplicó ninguna regla.
        """
        # 1. Setup
        # Mock MessageProcessingService para devolver "no_action" (ninguna regla aplicada)
        mock_message_processing_service.return_value.process_incoming_message_pre_ia.return_value = "no_action"
        mock_message_processing_service.return_value.process_incoming_message_post_ia.return_value = "no_action"
        
        # Mock Tenant Service para permitir la interacción
        mock_tenant_service.return_value.can_perform_interaction.return_value = True

        orchestrator = MessageProcessingSagaOrchestrator()
        orchestrator.message_processing_service = mock_message_processing_service.return_value
        orchestrator.tenant_service = mock_tenant_service.return_value

        mock_ai_instance = mock_ai_service.return_value

        from django.utils import timezone
        conversation_id = uuid.uuid4()
        start_event = MessageAdded(
            conversation_id=conversation_id,
            message_id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            customer_id=uuid.uuid4(),
            channel_id=uuid.uuid4(),
            content="This should be processed by AI",
            sender="customer",
            timestamp=timezone.now()
        )

        # 2. Act
        orchestrator.handle_new_message(start_event)

        # 3. Assert
        # Verificar que el servicio de procesamiento de mensajes pre-IA fue llamado
        orchestrator.message_processing_service.process_incoming_message_pre_ia.assert_called_once()
        
        # Verificar que el servicio de IA SÍ fue llamado
        mock_ai_instance.analyze_message_for_saga.assert_called_once()

        # Verificar que la saga SÍ fue creada
        saga = Saga.objects.get(context__conversation_id=str(conversation_id))
        self.assertEqual(saga.status, SagaStatus.PROCESSING.name)


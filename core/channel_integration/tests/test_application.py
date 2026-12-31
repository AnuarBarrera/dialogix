import pytest
import uuid
from typing import Dict, Any, Optional

from core.channel_integration.domain.entities import Channel
from core.channel_integration.domain.repositories import ChannelRepository
from core.channel_integration.domain.value_objects import ChannelType, ChannelConfiguration
from core.channel_integration.infrastructure.factories import ChannelAdapterFactory
from core.channel_integration.infrastructure.adapters import GmailAdapter, WebhookAdapter
from core.channel_integration.application.services import ChannelApplicationService
from core.shared.event_bus import EventBus
from core.shared.events import ResponseGenerated, MessageSentToChannel
from unittest.mock import patch, MagicMock # Added for mocking

# Event bus en memoria para pruebas
class InMemoryEventBus(EventBus):
    def __init__(self):
        self.published_events = []

    def publish(self, event):
        self.published_events.append(event)

    def get_published_events(self):
        return self.published_events

    def clear(self):
        self.published_events = []

class InMemoryChannelRepository(ChannelRepository):
    def __init__(self):
        self._channels = {}

    def save(self, channel: Channel):
        self._channels[channel.id] = channel

    def find_by_id(self, channel_id: uuid.UUID) -> Optional[Channel]:
        return self._channels.get(channel_id)

class InMemoryCustomerRepository:
    def __init__(self):
        self._customers = {}

    def save(self, customer):
        self._customers[customer.id] = customer

    def find_by_id(self, customer_id):
        return self._customers.get(customer_id)

    def find_by_contact(self, tenant_id, contact_value):
        for customer in self._customers.values():
            if customer.tenant_id == tenant_id:
                for contact in customer.contact_info:
                    if contact.value == contact_value:
                        return customer
        return None

@pytest.fixture
def event_bus():
    bus = InMemoryEventBus()
    EventBus.set_instance(bus)
    yield bus
    bus.clear()

# --- Pruebas para la Fábrica de Adaptadores ---

def test_factory_creates_gmail_adapter():
    adapter = ChannelAdapterFactory.create_adapter("gmail")
    assert isinstance(adapter, GmailAdapter)

def test_factory_creates_webhook_adapter():
    adapter = ChannelAdapterFactory.create_adapter("webhook")
    assert isinstance(adapter, WebhookAdapter)

def test_factory_raises_error_for_unsupported_type():
    with pytest.raises(ValueError, match="El tipo de canal 'telegram' no es soportado."):
        ChannelAdapterFactory.create_adapter("telegram")

# --- Pruebas para el Servicio de Aplicación ---

from core.tenant_management.application.services import TenantApplicationService
from core.tenant_management.tests.mocks import InMemoryTenantRepository, MOCK_PLANS


@pytest.fixture
def tenant_service() -> TenantApplicationService:
    """Prepara el servicio de tenants con un repositorio en memoria y planes mock."""
    tenant_repo = InMemoryTenantRepository(plans=MOCK_PLANS)
    return TenantApplicationService(tenant_repository=tenant_repo)


@pytest.fixture
def channel_service(tenant_service) -> ChannelApplicationService:
    factory = ChannelAdapterFactory()
    repository = InMemoryChannelRepository()
    customer_repository = InMemoryCustomerRepository()
    return ChannelApplicationService(
        factory=factory, 
        repository=repository, 
        customer_repository=customer_repository,
        tenant_application_service=tenant_service
    )

@pytest.mark.django_db
@patch('django_rq.get_queue')
def test_send_message_for_saga_enqueues_task(mock_get_queue, channel_service, event_bus, tenant_service):
    # Arrange
    mock_queue = MagicMock()
    mock_get_queue.return_value = mock_queue

    # Registrar un tenant de prueba
    from core.tenant_management.application.commands import RegisterTenantCommand
    from core.tenant_management.domain.value_objects import SubscriptionPlan
    tenant_dto = tenant_service.register_tenant(
        RegisterTenantCommand(name="Test Tenant", plan=SubscriptionPlan.FREE)
    )
    tenant_id = tenant_dto.tenant_id

    saga_id = uuid.uuid4()
    conversation_id = uuid.uuid4()
    customer_id = uuid.uuid4()
    channel_id = uuid.uuid4()

    response_event = ResponseGenerated(
        conversation_id=conversation_id,
        response_content="This is a test response",
        ai_model_used="gemini",
        customer_id=customer_id,
        channel_id=channel_id,
        tenant_id=tenant_id
    )

    # Act
    channel_service.send_message_for_saga(saga_id, response_event)

    # Assert
    mock_queue.enqueue.assert_called_once()
    call_kwargs = mock_queue.enqueue.call_args[1]
    
    from core.channel_integration.application.services import send_message_task
    assert call_kwargs['channel_id'] == channel_id
    assert call_kwargs['customer_id'] == customer_id
    assert call_kwargs['response_content'] == "This is a test response"
    assert call_kwargs['conversation_id'] == conversation_id


@pytest.mark.django_db
@patch('logging.getLogger')
@patch('core.channel_integration.application.services.EventBus')
@patch('core.channel_integration.application.services.build')
@patch('core.channel_integration.application.services.TenantApplicationService')
@patch('core.channel_integration.application.services.GmailAdapter')
@patch('core.channel_integration.application.services.ChannelModel')
def test_process_gmail_notification_logs_error_on_usage_limit(
    mock_channel_model, mock_gmail_adapter, mock_tenant_service, mock_gmail_build, mock_event_bus, mock_get_logger
):
    """
    Verifica que cuando un tenant excede su límite de uso, se registra un error
    y el mensaje NO se marca como leído.
    """
    # 1. Arrange
    from core.tenant_management.models import TenantModel
    tenant_id = uuid.uuid4()
    TenantModel.objects.create(id=tenant_id, name="Test Tenant", status="active")
    channel_id = uuid.uuid4()
    message_id_from_gmail = "gmail_message_123"

    # Mock del logger
    mock_logger = MagicMock()
    mock_get_logger.return_value = mock_logger

    # Mock para el QuerySet y el filtrado de canales
    mock_queryset = MagicMock()
    mock_channel_model.objects.filter.return_value = mock_queryset
    mock_queryset.exists.return_value = True
    
    # Mock para el canal que se va a procesar
    mock_channel_instance = MagicMock()
    mock_channel_instance.id = channel_id
    mock_channel_instance.tenant_id = tenant_id
    mock_channel_instance.last_history_id = "1000"  # menor que el history_id 1001 
    mock_channel_instance.credentials = {}
    mock_channel_instance.save = MagicMock()  # Para evitar errores en save()
    
    # El mock debe retornar una lista con el canal para que itere sobre él
    mock_queryset.all.return_value = [mock_channel_instance]  # .all() retorna lista
    mock_queryset.__iter__ = MagicMock(return_value=iter([mock_channel_instance]))
    mock_queryset.first.return_value = mock_channel_instance

    # Mock para el Tenant Service que indica que el límite fue excedido
    mock_tenant_service.return_value.can_perform_interaction.return_value = False

    # Mock para el Gmail Adapter que devuelve un nuevo mensaje
    mock_gmail_adapter.return_value.get_new_messages.return_value = {
        "status": "success",
        "data": [{
            "id": message_id_from_gmail,
            "from": "customer@example.com",
            "subject": "Help!",
            "body": "My account is not working."
        }]
    }

    # Mock para el servicio de la API de Gmail
    mock_gmail_service = MagicMock()
    mock_gmail_build.return_value = mock_gmail_service

    # 2. Act
    from core.channel_integration.application.services import process_gmail_notification_task
    process_gmail_notification_task(email_address="test@example.com", history_id="1001")

    # 3. Assert
    # Verificar que se llamó a la comprobación de interacción
    mock_tenant_service.return_value.can_perform_interaction.assert_called_once_with(tenant_id)

    # Verificar que se registró un warning en el log
    mock_logger.warning.assert_called()
    warning_call_args = mock_logger.warning.call_args[0][0]
    assert "has exceeded their usage limit" in warning_call_args
    assert "MessageAdded event not published" in warning_call_args

    # CRÍTICO: Verificar que NO se intentó marcar el mensaje como leído
    mock_gmail_service.users.return_value.messages.return_value.modify.assert_not_called()

    # Verificar que NO se publicó el evento MessageAdded
    mock_event_bus.publish.assert_not_called()

    # Verificar que el last_history_id del canal SÍ se actualizó
    mock_channel_instance.save.assert_called_once()
    assert mock_channel_instance.last_history_id == "1001"



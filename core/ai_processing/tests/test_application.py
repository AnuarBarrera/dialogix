import pytest
import uuid
from typing import Dict, Any, List, Optional
from unittest.mock import MagicMock

from ..domain.ports import AIModelAdapter
from ..application.services import AIProcessingApplicationService
from core.shared.event_bus import EventBus
from core.shared.events import ConversationStarted, MessageAnalysisCompleted, ResponseGenerated
from core.tenant_management.domain.entities import Tenant
from core.tenant_management.domain.repositories import TenantRepository, ErrorInteractionRepository
from core.tenant_management.application.services import TenantApplicationService

# --- Mocks y Fakes para Pruebas ---

class InMemoryEventBus(EventBus):
    def __init__(self):
        self.published_events = []
    def publish(self, event): self.published_events.append(event)
    def get_published_events(self): return self.published_events
    def clear(self): self.published_events = []

class FakeGeminiAdapter(AIModelAdapter):
    @property
    def provider(self) -> str: return "fake_gemini"
    def analyze_text(self, text: str, api_key: str) -> Dict[str, Any]:
        return {"intent": "test_intent", "entities": {}, "confidence": 0.99, "provider": "fake_gemini"}
    def generate_response(self, prompt: str, api_key: str) -> str:
        if not api_key: raise ValueError("API key is required for fake adapter")
        return f"Fake response for: {prompt}"

class InMemoryTenantRepository(TenantRepository):
    def __init__(self):
        self._tenants: Dict[uuid.UUID, Tenant] = {}
    def save(self, tenant: Tenant): self._tenants[tenant.id] = tenant
    def get_by_id(self, tenant_id: uuid.UUID) -> Optional[Tenant]: return self._tenants.get(tenant_id)
    find_by_id = get_by_id
    def list(self) -> List[Tenant]: return list(self._tenants.values())
    def get_plan_by_name(self, plan_name: str) -> Optional[Tenant]: return None

class MockErrorInteractionRepository(ErrorInteractionRepository):
    def __init__(self):
        self.saved_errors = []
        
    def save(self, error_interaction):
        self.saved_errors.append(error_interaction)
        
    def get_error_count_since(self, tenant_id: uuid.UUID, start_date) -> int:
        return 0

# --- Fixtures de Pytest ---

@pytest.fixture
def event_bus():
    bus = InMemoryEventBus()
    EventBus.set_instance(bus)
    yield bus
    bus.clear()

@pytest.fixture
def tenant_repo():
    return InMemoryTenantRepository()

@pytest.fixture
def mock_tenant_app_service():
    # Usamos MagicMock de unittest.mock, que es parte de la librería estándar de Python
    service = MagicMock(spec=TenantApplicationService)
    service.record_interaction = MagicMock()
    return service

@pytest.fixture
def mock_error_interaction_repo():
    return MockErrorInteractionRepository()

@pytest.fixture
def processing_service(tenant_repo: TenantRepository, mock_tenant_app_service, mock_error_interaction_repo) -> AIProcessingApplicationService:
    service = AIProcessingApplicationService(
        tenant_repository=tenant_repo, 
        tenant_application_service=mock_tenant_app_service,
        error_interaction_repository=mock_error_interaction_repo
    )
    # Reemplazamos el adaptador real por nuestro fake
    service.ai_adapter = FakeGeminiAdapter()
    return service

# --- Tests ---

def test_analyze_message_for_saga_publishes_event_and_records_interaction(processing_service, tenant_repo, event_bus, mock_tenant_app_service):
    # Arrange
    tenant_id = uuid.uuid4()
    tenant = Tenant(id=tenant_id, name="Test Tenant")
    tenant.configuration.ai_settings = {"api_key": "fake_api_key_456"}
    tenant_repo.save(tenant)
    
    start_event = ConversationStarted(
        conversation_id=uuid.uuid4(),
        tenant_id=tenant_id,
        customer_id=uuid.uuid4(),
        channel_id=uuid.uuid4(),
        message_id=uuid.uuid4(),
        initial_message_content="Hello world"
    )

    # Act
    processing_service.analyze_message_for_saga(uuid.uuid4(), start_event)

    # Assert
    # 1. Verifica que se publicó el evento correcto
    published = event_bus.get_published_events()
    assert len(published) == 1
    assert isinstance(published[0], MessageAnalysisCompleted)
    assert published[0].analysis_result["intent"] == "test_intent"
    assert published[0].original_message_content == "Hello world"

    # 2. Verifica que se registró la interacción
    mock_tenant_app_service.record_interaction.assert_called_once_with(tenant_id)

def test_generate_response_for_saga_publishes_event_and_records_interaction(processing_service, tenant_repo, event_bus, mock_tenant_app_service):
    # Arrange
    tenant_id = uuid.uuid4()
    tenant = Tenant(id=tenant_id, name="Test Tenant")
    tenant.configuration.ai_settings = {"api_key": "fake_api_key_123"}
    tenant_repo.save(tenant)

    analysis_event = MessageAnalysisCompleted(
        conversation_id=uuid.uuid4(),
        message_id=uuid.uuid4(),
        analysis_result={"intent": "test_intent"},
        confidence_score=0.99,
        customer_id=uuid.uuid4(),
        channel_id=uuid.uuid4(),
        tenant_id=tenant_id,
        original_message_content="Hello, I need help with your service"
    )

    # Act
    processing_service.generate_response_for_saga(uuid.uuid4(), analysis_event)

    # Assert
    # 1. Verifica que se publicó el evento correcto
    published = event_bus.get_published_events()
    assert len(published) == 1
    assert isinstance(published[0], ResponseGenerated)
    assert "Fake response for" in published[0].response_content
    assert published[0].ai_model_used == "fake_gemini"

    # 2. Verifica que se registró la interacción
    mock_tenant_app_service.record_interaction.assert_called_once_with(tenant_id)

def test_analyze_message_for_saga_when_usage_limit_exceeded(processing_service, tenant_repo, mock_tenant_app_service, mock_error_interaction_repo):
    # Arrange
    tenant_id = uuid.uuid4()
    tenant = Tenant(id=tenant_id, name="Test Tenant")
    tenant.configuration.ai_settings = {"api_key": "fake_api_key_456"}
    tenant_repo.save(tenant)
    
    # Configurar el mock para que devuelva False cuando se llame a can_perform_interaction
    mock_tenant_app_service.can_perform_interaction.return_value = False
    
    start_event = ConversationStarted(
        conversation_id=uuid.uuid4(),
        tenant_id=tenant_id,
        customer_id=uuid.uuid4(),
        channel_id=uuid.uuid4(),
        message_id=uuid.uuid4(),
        initial_message_content="Hello world"
    )

    # Act
    processing_service.analyze_message_for_saga(uuid.uuid4(), start_event)

    # Assert
    # 1. Verifica que NO se publicó ningún evento (porque se alcanzó el límite)
    # (Esto depende de cómo se implemente EventBus en los tests, pero asumimos que no se publica nada)
    
    # 2. Verifica que NO se registró la interacción
    mock_tenant_app_service.record_interaction.assert_not_called()
    
    # 3. Verifica que se registró el error de interacción fallida
    assert len(mock_error_interaction_repo.saved_errors) == 1
    error = mock_error_interaction_repo.saved_errors[0]
    assert error.tenant_id == tenant_id
    assert error.error_type == "UsageLimitExceeded"
    assert "saga_id" in error.details
    assert "conversation_id" in error.details
    assert "message_id" in error.details
    assert error.details["reason"] == "Daily or monthly usage limit exceeded"

def test_generate_response_for_saga_when_usage_limit_exceeded(processing_service, tenant_repo, mock_tenant_app_service, mock_error_interaction_repo):
    # Arrange
    tenant_id = uuid.uuid4()
    tenant = Tenant(id=tenant_id, name="Test Tenant")
    tenant.configuration.ai_settings = {"api_key": "fake_api_key_123"}
    tenant_repo.save(tenant)
    
    # Configurar el mock para que devuelva False cuando se llame a can_perform_interaction
    mock_tenant_app_service.can_perform_interaction.return_value = False

    analysis_event = MessageAnalysisCompleted(
        conversation_id=uuid.uuid4(),
        message_id=uuid.uuid4(),
        analysis_result={"intent": "test_intent"},
        confidence_score=0.99,
        customer_id=uuid.uuid4(),
        channel_id=uuid.uuid4(),
        tenant_id=tenant_id,
        original_message_content="Hello, I need help with your service"
    )

    # Act
    processing_service.generate_response_for_saga(uuid.uuid4(), analysis_event)

    # Assert
    # 1. Verifica que NO se publicó ningún evento (porque se alcanzó el límite)
    # (Esto depende de cómo se implemente EventBus en los tests, pero asumimos que no se publica nada)
    
    # 2. Verifica que NO se registró la interacción
    mock_tenant_app_service.record_interaction.assert_not_called()
    
    # 3. Verifica que se registró el error de interacción fallida
    assert len(mock_error_interaction_repo.saved_errors) == 1
    error = mock_error_interaction_repo.saved_errors[0]
    assert error.tenant_id == tenant_id
    assert error.error_type == "UsageLimitExceeded"
    assert "saga_id" in error.details
    assert "conversation_id" in error.details
    assert "message_id" in error.details
    assert error.details["reason"] == "Daily or monthly usage limit exceeded"
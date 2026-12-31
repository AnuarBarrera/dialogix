
import uuid
import pytest
from typing import Optional, Dict
from core.channel_integration.domain.entities import Customer
from core.channel_integration.domain.repositories import CustomerRepository
from ..application.services import ConversationApplicationService
from ..application.dtos import ConversationDTO
from .test_domain import InMemoryConversationRepository # Reutilizamos el mock

# Creamos un CustomerRepository en memoria para los tests
class InMemoryCustomerRepository(CustomerRepository):
    def __init__(self):
        self._customers: Dict[uuid.UUID, Customer] = {}

    def save(self, customer: Customer):
        self._customers[customer.id] = customer

    def find_by_id(self, customer_id: uuid.UUID) -> Optional[Customer]:
        return self._customers.get(customer_id)

    def find_by_contact(self, tenant_id: uuid.UUID, contact_value: str) -> Optional[Customer]:
        # Para los tests, asumimos que el contact_info es el user_id
        # y que ya existe un cliente con ese email/id.
        for customer in self._customers.values():
            # En un test, podemos ignorar el tenant_id si la lógica no depende de él.
            if contact_value in customer.contact_info:
                return customer
        return None

    def find_by_contact_value_and_tenant(self, tenant_id: uuid.UUID, contact_value: str) -> Optional[Customer]:
        for customer in self._customers.values():
            if customer.tenant_id == tenant_id and contact_value in customer.contact_info:
                return customer
        return None

@pytest.fixture
def in_memory_customer_repo() -> InMemoryCustomerRepository:
    return InMemoryCustomerRepository()

@pytest.fixture
def app_service(in_memory_customer_repo) -> ConversationApplicationService:
    """Fixture para inicializar el servicio de aplicación con repos en memoria."""
    return ConversationApplicationService(
        InMemoryConversationRepository(),
        in_memory_customer_repo
    )

# Helper para asegurar que un cliente exista antes de los tests
def _ensure_customer_exists(repo: InMemoryCustomerRepository, tenant_id: uuid.UUID, user_id: str) -> Customer:
    customer = Customer(id=uuid.uuid4(), tenant_id=tenant_id, name="Test Customer", contact_info=[user_id])
    repo.save(customer)
    return customer

def test_start_new_conversation_app_service(app_service: ConversationApplicationService, in_memory_customer_repo):
    tenant_id = uuid.uuid4()
    user_id = "test@example.com"
    channel_id = uuid.uuid4()
    _ensure_customer_exists(in_memory_customer_repo, tenant_id, user_id)
    
    result_dto = app_service.start_new_conversation(
        tenant_id=tenant_id,
        user_id=user_id,
        channel_id=channel_id,
        initial_message="Hello from app"
    )

    assert isinstance(result_dto, ConversationDTO)
    assert result_dto.user_id == user_id
    assert len(result_dto.messages) == 1
    assert result_dto.messages[0].content == "Hello from app"

def test_add_message_to_existing_conversation(app_service: ConversationApplicationService, in_memory_customer_repo):
    # Primero, creamos una conversación
    tenant_id = uuid.uuid4()
    user_id = "test_add@example.com"
    _ensure_customer_exists(in_memory_customer_repo, tenant_id, user_id)
    
    convo_dto = app_service.start_new_conversation(
        tenant_id=tenant_id,
        user_id=user_id,
        channel_id=uuid.uuid4(),
        initial_message="Initial"
    )

    # Luego, añadimos un mensaje
    updated_dto = app_service.add_message_to_conversation(
        conversation_id=convo_dto.id,
        content="New message",
        sender="USER"
    )

    assert len(updated_dto.messages) == 2
    assert updated_dto.messages[1].content == "New message"

def test_get_conversation_details(app_service: ConversationApplicationService, in_memory_customer_repo):
    tenant_id = uuid.uuid4()
    user_id = "details@example.com"
    _ensure_customer_exists(in_memory_customer_repo, tenant_id, user_id)

    convo_dto = app_service.start_new_conversation(
        tenant_id=tenant_id,
        user_id=user_id,
        channel_id=uuid.uuid4(),
        initial_message="Details"
    )

    details_dto = app_service.get_conversation_details(convo_dto.id)

    assert details_dto.id == convo_dto.id
    assert details_dto.user_id == user_id

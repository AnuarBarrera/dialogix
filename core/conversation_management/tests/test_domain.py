
import uuid
import pytest
from datetime import datetime
from ..domain.models import Conversation, ConversationState
from ..domain.services import ConversationService
from ..domain.repositories import ConversationRepository
from core.channel_integration.domain.repositories import CustomerRepository
from typing import Optional

# Mock del Repositorio para las pruebas
class InMemoryConversationRepository(ConversationRepository):
    def __init__(self):
        self._conversations = {}

    def get_by_id(self, conversation_id: uuid.UUID) -> Optional[Conversation]:
        return self._conversations.get(conversation_id)

    def save(self, conversation: Conversation):
        self._conversations[conversation.id] = conversation

    def get_active_conversation(self, user_id: str, channel_id: uuid.UUID) -> Optional[Conversation]:
        for conv in self._conversations.values():
            if conv.user_id == user_id and conv.channel_id == channel_id and conv.state == ConversationState.ACTIVE:
                return conv
        return None

class InMemoryCustomerRepository(CustomerRepository):
    def __init__(self):
        self._customers = {}

    def save(self, customer) -> None:
        self._customers[customer.id] = customer

    def find_by_id(self, customer_id: uuid.UUID):
        return self._customers.get(customer_id)

    def find_by_contact(self, tenant_id: uuid.UUID, contact_value: str):
        # Para las pruebas de dominio, asumimos que el cliente siempre existe.
        # Devolvemos un objeto mock simple que simula un cliente.
        from unittest.mock import MagicMock
        return MagicMock()

    def find_by_contact_value_and_tenant(self, tenant_id: uuid.UUID, contact_value: str):
        # Este método no es usado por ConversationService, pero es requerido por la interfaz.
        for customer in self._customers.values():
            if customer.tenant_id == tenant_id:
                # Asumimos que contact_info es una lista de objetos ContactInfo
                for contact in customer.contact_info:
                    if contact.value == contact_value:
                        return customer
        return None

# Pruebas para el Agregado Conversation
def test_add_message_to_active_conversation():
    convo = Conversation(tenant_id=uuid.uuid4(), user_id="test_user", channel_id=uuid.uuid4())
    convo.add_message("Hello", "USER")
    assert len(convo.messages) == 1
    assert convo.messages[0].content == "Hello"

def test_cannot_add_message_to_closed_conversation():
    convo = Conversation(tenant_id=uuid.uuid4(), user_id="test_user", channel_id=uuid.uuid4())
    convo.close()
    with pytest.raises(ValueError):
        convo.add_message("Hello", "USER")

# Pruebas para el Servicio de Dominio
def test_create_new_conversation():
    repo = InMemoryConversationRepository()
    customer_repo = InMemoryCustomerRepository()
    service = ConversationService(repo, customer_repo)
    tenant_id = uuid.uuid4()
    user_id = "new_user"
    channel_id = uuid.uuid4()

    convo = service.create_new_conversation(tenant_id, user_id, channel_id, "Hi there", "USER")

    assert convo is not None
    assert convo.tenant_id == tenant_id
    assert len(convo.messages) == 1
    assert repo.get_by_id(convo.id) is not None

def test_cannot_create_conversation_if_one_is_active():
    repo = InMemoryConversationRepository()
    customer_repo = InMemoryCustomerRepository()
    service = ConversationService(repo, customer_repo)
    tenant_id = uuid.uuid4()
    user_id = "active_user"
    channel_id = uuid.uuid4()

    # Creamos una primera conversación
    service.create_new_conversation(tenant_id, user_id, channel_id, "First message", "USER")

    # Intentamos crear otra
    with pytest.raises(ValueError):
        service.create_new_conversation(tenant_id, user_id, channel_id, "Second message", "USER")

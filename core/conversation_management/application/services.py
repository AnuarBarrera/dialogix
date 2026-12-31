import uuid
from .dtos import ConversationDTO, MessageDTO
from ..domain.repositories import ConversationRepository
from core.channel_integration.domain.repositories import CustomerRepository
from ..domain.services import ConversationService
from ..domain.models import Conversation, ConversationState
from core.shared.event_bus import EventBus, register_handler
from core.shared.events import ConversationStarted, MessageAdded

class ConversationApplicationService:
    """
    Servicio de Aplicación que orquesta los casos de uso.
    """

    def __init__(self, conversation_repository: ConversationRepository, customer_repository: CustomerRepository):
        self.repo = conversation_repository
        self.customer_repo = customer_repository
        self.domain_service = ConversationService(self.repo, self.customer_repo)

    def start_new_conversation(self, tenant_id: uuid.UUID, user_id: str, channel_id: uuid.UUID, initial_message: str) -> ConversationDTO:
        """
        Caso de uso: Iniciar una nueva conversación.
        """
        # El sender del primer mensaje siempre es el usuario
        sender = "USER"
        
        conversation = self.domain_service.create_new_conversation(
            tenant_id=tenant_id,
            user_id=user_id,
            channel_id=channel_id,
            initial_message=initial_message,
            sender=sender
        )

        # Publicar el evento de inicio de conversación
        customer = self.customer_repo.find_by_contact(tenant_id, user_id)
        # Esta comprobación ya la hace el domain_service, pero la necesitamos para obtener el customer.id
        if not customer:
             raise ValueError(f"Customer not found for user_id: {user_id} - this should not happen.")

        event = ConversationStarted(
            conversation_id=conversation.id,
            tenant_id=tenant_id,
            customer_id=customer.id,
            channel_id=conversation.channel_id,
            message_id=conversation.messages[0].id,
            initial_message_content=initial_message
        )
        EventBus.publish(event)

        return self._to_dto(conversation)

    def add_message_to_conversation(self, conversation_id: uuid.UUID, content: str, sender: str) -> ConversationDTO:
        """
        Caso de uso: Añadir un mensaje a una conversación existente.
        """
        conversation = self.repo.get_by_id(conversation_id)
        if not conversation:
            raise ValueError("Conversation not found.")

        conversation.add_message(content, sender)
        self.repo.save(conversation)

        # Buscar el cliente para obtener su UUID real
        customer = self.customer_repo.find_by_contact(conversation.tenant_id, conversation.user_id)
        if not customer:
            raise ValueError(f"Cannot add message, customer not found for user_id: {conversation.user_id}")

        # Publicar evento de nuevo mensaje con el UUID correcto
        message = conversation.messages[-1]
        event = MessageAdded(
            conversation_id=conversation.id,
            message_id=message.id,
            tenant_id=conversation.tenant_id,
            customer_id=customer.id, # Usar el UUID del cliente encontrado
            channel_id=conversation.channel_id,
            content=message.content,
            sender=message.sender,
            timestamp=message.timestamp
        )
        EventBus.publish(event)
        
        return self._to_dto(conversation)

    def get_conversation_details(self, conversation_id: uuid.UUID) -> ConversationDTO:
        """
        Caso de uso: Obtener los detalles de una conversación.
        """
        conversation = self.repo.get_by_id(conversation_id)
        if not conversation:
            raise ValueError("Conversation not found.")
            
        return self._to_dto(conversation)

    def _to_dto(self, conversation: Conversation) -> ConversationDTO:
        """
        Convierte un agregado de dominio Conversation a su DTO.
        """
        return ConversationDTO(
            id=conversation.id,
            tenant_id=conversation.tenant_id,
            user_id=conversation.user_id,
            channel_id=conversation.channel_id,
            state=conversation.state.value,
            messages=[
                MessageDTO(
                    id=msg.id,
                    content=msg.content,
                    sender=msg.sender,
                    timestamp=msg.timestamp
                )
                for msg in conversation.messages
            ],
            created_at=conversation.created_at,
            updated_at=conversation.updated_at
        )

# --- Event Handlers ---

def handle_message_added(event: MessageAdded):
    """
    Event handler to start a conversation when a message is added from a channel.
    This is the crucial link between receiving a message and persisting a conversation.
    """
    from ..infrastructure.repositories import DjangoConversationRepository
    from core.channel_integration.infrastructure.repositories import DjangoCustomerRepository

    # We need to check if a conversation already exists for this customer.
    # The event's `conversation_id` might be a placeholder or a real one.
    # A more robust check is to find an active conversation for the customer.
    
    convo_repo = DjangoConversationRepository()
    customer_repo = DjangoCustomerRepository()

    # Find if there's an open conversation for this customer
    existing_conversation = convo_repo.find_active_by_customer_id(event.customer_id)

    if existing_conversation:
        # If a conversation exists, just add the message WITHOUT publishing new events
        print(f"Adding message to existing conversation {existing_conversation.id} for customer {event.customer_id}")
        
        # Directly add message to avoid infinite loop from event publishing
        existing_conversation.add_message(event.content, event.sender)
        convo_repo.save(existing_conversation)
        print(f"Message added to existing conversation {existing_conversation.id} without publishing new events")
    else:
        # If no conversation exists, start a new one
        print(f"Starting new conversation for customer {event.customer_id}")
        # We need the user_id (contact info) from the customer to start the conversation
        customer = customer_repo.find_by_id(event.customer_id)
        if not customer:
            print(f"CRITICAL: Customer with ID {event.customer_id} not found. Cannot create conversation.")
            return
        
        # Assuming the first contact info is the relevant user_id
        user_id = None
        if customer.contact_info:
            for contact in customer.contact_info:
                if "@" in contact.value:
                    user_id = contact.value
                    break
        if not user_id:
            print(f"CRITICAL: Customer {customer.id} has no contact info. Cannot create conversation.")
            return

        service = ConversationApplicationService(convo_repo, customer_repo)
        service.start_new_conversation(
            tenant_id=event.tenant_id,
            user_id=user_id,
            channel_id=event.channel_id,
            initial_message=event.content
        )

# Register the handler
register_handler(MessageAdded, handle_message_added)
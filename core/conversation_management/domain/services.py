import uuid
from .models import Conversation
from .repositories import ConversationRepository
from core.channel_integration.domain.repositories import CustomerRepository

class ConversationService:
    """
    Servicio de Dominio para operaciones que no encajan en el agregado.
    """

    def __init__(self, repository: ConversationRepository, customer_repository: CustomerRepository):
        self.repository = repository
        self.customer_repository = customer_repository

    def create_new_conversation(self, tenant_id: uuid.UUID, user_id: str, channel_id: uuid.UUID, initial_message: str, sender: str) -> Conversation:
        """
        Crea una nueva conversación si no existe una activa para el usuario y canal.
        """
        # Lógica de negocio: Verificar que el cliente existe antes de crear.
        customer = self.customer_repository.find_by_contact(tenant_id, user_id)
        if not customer:
            raise ValueError(f"Cannot start conversation, customer not found for user_id: {user_id}")

        # Lógica de negocio: No se puede crear una nueva si ya hay una activa.
        existing_conversation = self.repository.get_active_conversation(user_id, channel_id)
        if existing_conversation:
            raise ValueError("An active conversation already exists for this user and channel.")

        # Creación del agregado
        new_conversation = Conversation(
            tenant_id=tenant_id,
            user_id=user_id,
            channel_id=channel_id
        )
        new_conversation.add_message(content=initial_message, sender=sender)
        
        # Persistencia a través del repositorio
        self.repository.save(new_conversation)
        
        return new_conversation
import uuid
from typing import Optional

from ..domain.models import Conversation, Message, ConversationState
from ..domain.repositories import ConversationRepository
from .models import ConversationModel, MessageModel
from core.channel_integration.infrastructure.models import CustomerModel

class DjangoConversationRepository(ConversationRepository):
    """
    Implementación del Repositorio de Conversaciones usando Django ORM.
    """

    def get_by_id(self, conversation_id: uuid.UUID) -> Optional[Conversation]:
        try:
            conversation_model = ConversationModel.objects.get(id=conversation_id)
            return self._to_domain(conversation_model)
        except ConversationModel.DoesNotExist:
            return None

    def save(self, conversation: Conversation):
        conversation_model, created = ConversationModel.objects.update_or_create(
            id=conversation.id,
            defaults={
                'tenant_id': conversation.tenant_id,
                'user_id': conversation.user_id,
                'channel_id': conversation.channel_id,
                'state': conversation.state.value,
            }
        )
        
        # Guardar o actualizar mensajes
        # This is inefficient for just adding messages. A better approach would be to only add new ones.
        # For now, keeping the logic as is to avoid breaking changes.
        MessageModel.objects.filter(conversation=conversation_model).delete()
        for msg in conversation.messages:
            MessageModel.objects.create(
                id=msg.id,
                conversation=conversation_model,
                content=msg.content,
                sender=msg.sender,
                timestamp=msg.timestamp
            )

    def get_active_conversation(self, user_id: str, channel_id: uuid.UUID) -> Optional[Conversation]:
        try:
            conversation_model = ConversationModel.objects.get(
                user_id=user_id, 
                channel_id=channel_id, 
                state=ConversationState.ACTIVE.value
            )
            return self._to_domain(conversation_model)
        except ConversationModel.DoesNotExist:
            return None

    def find_active_by_customer_id(self, customer_id: uuid.UUID) -> Optional[Conversation]:
        """
        Finds an active conversation for a given customer.
        """
        try:
            # First, find the customer to get their contact info (user_id)
            customer = CustomerModel.objects.get(id=customer_id)
            # Assuming the first contact info is the identifier used in conversations
            user_id = customer.contact_info.get('email') if customer.contact_info else None
            if not user_id:
                return None

            conversation_model = ConversationModel.objects.filter(
                user_id=user_id,
                tenant_id=customer.tenant_id,
                state=ConversationState.ACTIVE.value
            ).latest('updated_at') # Get the most recently updated active conversation
            return self._to_domain(conversation_model)
        except (CustomerModel.DoesNotExist, ConversationModel.DoesNotExist):
            return None

    def _to_domain(self, conversation_model: ConversationModel) -> Conversation:
        messages = [
            Message(
                id=msg.id,
                content=msg.content,
                sender=msg.sender,
                timestamp=msg.timestamp
            )
            for msg in conversation_model.messages.all().order_by('timestamp')
        ]
        
        return Conversation(
            id=conversation_model.id,
            tenant_id=conversation_model.tenant_id,
            user_id=conversation_model.user_id,
            channel_id=conversation_model.channel_id,
            state=ConversationState(conversation_model.state),
            messages=messages,
            created_at=conversation_model.created_at,
            updated_at=conversation_model.updated_at
        )
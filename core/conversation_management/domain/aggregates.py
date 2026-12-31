from .entities import Conversation, Message
from .value_objects import ConversationStatus, Priority
from datetime import datetime, timedelta
from typing import List, Optional

class ConversationAggregate:
    def __init__(self, conversation: Conversation):
        self._conversation = conversation

    @property
    def conversation(self) -> Conversation:
        return self._conversation

    def add_message(self, message: Message):
        # Regla de negocio: Los mensajes deben estar en orden cronológico
        if self._conversation.messages and message.timestamp < self._conversation.messages[-1].timestamp:
            raise ValueError("Messages must be in chronological order.")
        
        # Regla de negocio: Una conversación cerrada no puede recibir nuevos mensajes
        if self._conversation.status == ConversationStatus(status="closed").status:
            raise ValueError("Cannot add message to a closed conversation.")

        self._conversation.add_message(message)

    def close_conversation(self, reason: str):
        self._conversation.close(reason)

    def escalate_conversation(self, reason: str):
        self._conversation.escalate(reason)

    def auto_close_inactive(self):
        # Regla de negocio: Cerrar conversaciones inactivas después de 24 horas
        if self._conversation.status == ConversationStatus(status="active").status:
            last_activity = self._conversation.updated_at
            if datetime.now() - last_activity > timedelta(hours=24):
                self._conversation.close("CLOSED_INACTIVE")
                print(f"Conversación {self._conversation.conversation_id} cerrada por inactividad.")

    def merge_duplicate_conversations(self, existing_conversation_aggregate: 'ConversationAggregate'):
        # Regla de negocio: Fusionar conversaciones duplicadas del mismo customer
        # Esta lógica es más compleja y podría implicar un servicio de dominio
        # Por simplicidad, aquí solo se muestra la intención.
        print(f"Intentando fusionar conversación {self._conversation.conversation_id} con {existing_conversation_aggregate.conversation.conversation_id}")
        # Lógica de fusión real (ej: mover mensajes, actualizar referencias, etc.)

    # Otros métodos que representen el comportamiento del agregado

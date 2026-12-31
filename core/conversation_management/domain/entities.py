from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional

@dataclass
class Message:
    message_id: str
    conversation_id: str
    sender_type: str  # e.g., "customer", "agent", "bot"
    content: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)

    def classify(self) -> None:
        """Clasifica el contenido del mensaje."""
        print(f"Clasificando mensaje {self.message_id}...")
        # Lógica de clasificación aquí

    def extract_intent(self) -> None:
        """Extrae la intención del mensaje."""
        print(f"Extrayendo intención del mensaje {self.message_id}...")
        # Lógica de extracción de intención aquí

    def mark_as_processed(self) -> None:
        """Marca el mensaje como procesado."""
        print(f"Marcando mensaje {self.message_id} como procesado.")
        # Lógica para marcar como procesado

@dataclass
class Conversation:
    conversation_id: str
    customer_id: str
    channel: str
    status: str  # e.g., "active", "paused", "closed", "escalated"
    priority: str  # e.g., "low", "medium", "high"
    created_at: datetime
    updated_at: datetime
    messages: List[Message] = field(default_factory=list)

    def start(self, initial_message: Message) -> None:
        """Inicia una nueva conversación."""
        if not self.messages:
            self.messages.append(initial_message)
            self.status = "active"
            self.created_at = datetime.now()
            self.updated_at = datetime.now()
            print(f"Conversación {self.conversation_id} iniciada con mensaje {initial_message.message_id}.")
        else:
            print("La conversación ya ha sido iniciada.")

    def add_message(self, message: Message) -> None:
        """Añade un nuevo mensaje a la conversación."""
        self.messages.append(message)
        self.updated_at = datetime.now()
        print(f"Mensaje {message.message_id} añadido a la conversación {self.conversation_id}.")

    def pause(self) -> None:
        """Pausa la conversación."""
        if self.status == "active":
            self.status = "paused"
            self.updated_at = datetime.now()
            print(f"Conversación {self.conversation_id} pausada.")
        else:
            print(f"No se puede pausar la conversación {self.conversation_id} en estado {self.status}.")

    def escalate(self, reason: str) -> None:
        """Escala la conversación."""
        if self.status != "closed":
            self.status = "escalated"
            self.priority = "high"
            self.updated_at = datetime.now()
            print(f"Conversación {self.conversation_id} escalada por razón: {reason}.")
        else:
            print(f"No se puede escalar la conversación {self.conversation_id} en estado {self.status}.")

    def close(self, reason: str) -> None:
        """Cierra la conversación."""
        if self.status != "closed":
            self.status = "closed"
            self.updated_at = datetime.now()
            print(f"Conversación {self.conversation_id} cerrada por razón: {reason}.")
        else:
            print(f"La conversación {self.conversation_id} ya está cerrada.")

    def continue_conversation(self) -> None:
        """Continúa una conversación pausada."""
        if self.status == "paused":
            self.status = "active"
            self.updated_at = datetime.now()
            print(f"Conversación {self.conversation_id} reanudada.")
        else:
            print(f"No se puede reanudar la conversación {self.conversation_id} en estado {self.status}.")

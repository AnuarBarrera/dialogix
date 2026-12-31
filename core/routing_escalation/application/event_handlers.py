import logging
import uuid
from core.shared.events import EscalationMessage
from core.shared.event_bus import register_handler
from core.channel_integration.infrastructure.factories import ChannelAdapterFactory
from core.channel_integration.infrastructure.repositories import DjangoChannelRepository
from core.channel_integration.infrastructure.models import ChannelModel

logger = logging.getLogger(__name__)

class EscalationEventHandler:
    def __init__(self):
        self.factory = ChannelAdapterFactory()
        self.channel_repository = DjangoChannelRepository()
    
    def handle_escalation_message(self, event: EscalationMessage):
        """
        Maneja eventos de escalación reenviando el email al destinatario especificado.
        """
        logger.info(f"EscalationEventHandler: Procesando mensaje de escalación para tenant {event.tenant_id}")
        
        try:
            # Buscar un canal de email activo para el tenant
            channel_model = ChannelModel.objects.filter(
                tenant_id=event.tenant_id, 
                type="EMAIL", 
                is_active=True
            ).first()
            
            if not channel_model:
                logger.error(f"EscalationEventHandler: No active email channel found for tenant {event.tenant_id}")
                return
            
            logger.info(f"EscalationEventHandler: Found email channel {channel_model.id} for tenant {event.tenant_id}")
            
            # Crear adapter y enviar mensaje
            adapter = self.factory.create_adapter("EMAIL")
            
            logger.info(f"EscalationEventHandler: Sending escalation email to {event.recipient}")
            # Preparar config con el subject incluido
            escalation_config = dict(channel_model.credentials)
            escalation_config['subject'] = event.subject
            escalation_config['recipient_email'] = event.recipient
            escalation_config['is_escalation_notification'] = True  # Marcar como email de escalamiento
            
            result = adapter.send_message(
                recipient=event.recipient,
                message=event.content,
                config=escalation_config
            )
            
            logger.info(f"EscalationEventHandler: Email sent successfully. Result: {result}")
            
        except Exception as e:
            logger.error(f"EscalationEventHandler: Error sending escalation message: {e}", exc_info=True)

# Instanciar y registrar el handler
escalation_handler = EscalationEventHandler()
register_handler(EscalationMessage, escalation_handler.handle_escalation_message)

logger.info("EscalationEventHandler registered successfully")
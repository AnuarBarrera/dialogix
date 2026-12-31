from typing import Dict, Any
from core.routing_escalation.domain.entities import EscalationRule

class EscalationRuleEvaluator:
    """Servicio de dominio para evaluar si un mensaje debe ser escalado según las reglas"""
    
    @staticmethod
    def should_escalate(message_data: Dict[str, Any], rule: EscalationRule) -> bool:
        """
        Determina si un mensaje debe ser escalado según una regla específica.
        
        Args:
            message_data: Diccionario con los datos del mensaje
            rule: Regla de escalación a aplicar
            
        Returns:
            bool: True si debe ser escalado, False en caso contrario
        """
        # Verificar tipo de regla
        if rule.rule_type.value == 'domain':
            # Lógica para reglas basadas en dominio
            sender_email = message_data.get('sender_email', '')
            domain = sender_email.split('@')[-1] if '@' in sender_email else ''
            return domain in rule.conditions.get('domains', [])
            
        elif rule.rule_type.value == 'user':
            # Lógica para reglas basadas en usuario
            sender_email = message_data.get('sender_email', '')
            return sender_email in rule.conditions.get('users', [])
            
        elif rule.rule_type.value == 'message_reason':
            # Lógica para reglas basadas en razón del mensaje
            message_content = message_data.get('content', '').lower()
            keywords = rule.conditions.get('keywords', [])
            return any(keyword.lower() in message_content for keyword in keywords)
            
        return False

class EscalationActionExecutor:
    """Servicio de dominio para ejecutar las acciones de escalación"""
    
    def __init__(self, channel_service):
        self.channel_service = channel_service
    
    def execute_action(self, rule: EscalationRule, message_data: Dict[str, Any]) -> None:
        """
        Ejecuta la acción de escalación definida en la regla.
        
        Args:
            rule: Regla de escalación con la acción a ejecutar
            message_data: Diccionario con los datos del mensaje
        """
        action_type = rule.action_type.value
        tenant_id = message_data.get('tenant_id')
        message_id = message_data.get('message_id')
        
        if action_type == 'mark_as_read':
            # Lógica para marcar como leído
            print(f"Marcando mensaje {message_id} como leído")
            # Aquí se llamaría al servicio de canal para marcar como leído
            
        elif action_type == 'forward':
            # Lógica para reenviar a otro correo
            if rule.forward_email:
                print(f"Reenviando mensaje {message_id} a {rule.forward_email}")
                # Aquí se llamaría al servicio de canal para enviar el mensaje
                self.channel_service.send_message(
                    tenant_id=tenant_id,
                    channel_type='email',
                    recipient=rule.forward_email,
                    content=message_data.get('content', ''),
                    subject=f"Escalado: {message_data.get('subject', 'Sin asunto')}"
                )
                
        elif action_type == 'respond':
            # Lógica para solo responder
            if rule.reply_template:
                print(f"Respondiendo al mensaje {message_id}")
                # Aquí se llamaría al servicio de canal para enviar la respuesta
                self.channel_service.send_message(
                    tenant_id=tenant_id,
                    channel_type='email',
                    recipient=message_data.get('sender_email', ''),
                    content=rule.reply_template,
                    subject=f"Re: {message_data.get('subject', 'Sin asunto')}"
                )
                
        elif action_type == 'respond_and_forward':
            # Lógica para responder y escalar
            if rule.reply_template and rule.forward_email:
                print(f"Respondiendo al mensaje {message_id} y reenviando a {rule.forward_email}")
                # Responder al remitente
                self.channel_service.send_message(
                    tenant_id=tenant_id,
                    channel_type='email',
                    recipient=message_data.get('sender_email', ''),
                    content=rule.reply_template,
                    subject=f"Re: {message_data.get('subject', 'Sin asunto')}"
                )
                # Reenviar a correo de escalación
                self.channel_service.send_message(
                    tenant_id=tenant_id,
                    channel_type='email',
                    recipient=rule.forward_email,
                    content=message_data.get('content', ''),
                    subject=f"Escalado: {message_data.get('subject', 'Sin asunto')}"
                )
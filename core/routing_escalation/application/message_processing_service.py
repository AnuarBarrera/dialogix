import logging
import uuid
from typing import Dict, Any
from datetime import datetime, UTC

from core.routing_escalation.application.escalation_services import EscalationApplicationService
from core.routing_escalation.domain.entities import EscalationRule
from core.channel_integration.application.services import ChannelApplicationService
from core.tenant_management.application.services import TenantApplicationService
from core.tenant_management.domain.repositories import ErrorInteractionRepository
from django.conf import settings
from core.channel_integration.infrastructure.models import ChannelModel
from core.routing_escalation.infrastructure.models import EscalationCaseModel
from core.conversation_management.infrastructure.models import ConversationModel
from core.shared.events import EscalationMessage
from core.shared.event_bus import EventBus

logger = logging.getLogger(__name__)

class MessageProcessingService:
    def __init__(self, escalation_service: EscalationApplicationService, 
                 channel_service: ChannelApplicationService,
                 tenant_service: TenantApplicationService,
                 error_repository: ErrorInteractionRepository):
        self.escalation_service = escalation_service
        self.channel_service = channel_service
        self.tenant_service = tenant_service
        self.error_repository = error_repository

    def process_incoming_message(self, message_data: Dict[str, Any], customer_id: uuid.UUID) -> str:
        """
        Procesa un mensaje entrante para determinar si debe ser escalado.
        Devuelve una cadena indicando la acción realizada, o 'no_action' si no se aplicó ninguna regla.
        """
        tenant_id = message_data.get('tenant_id')
        message_id = message_data.get('message_id')
        sender_email = message_data.get('sender_email', '')
        
        # Verificar si el mensaje es del propio usuario o una notificación del sistema
        if self._is_user_or_notification(sender_email, tenant_id):
            logger.info(f"Mensaje de {sender_email} descartado (auto-enviado o notificación del sistema)")
            return "no_action"
            
        # Verificar si el mensaje ya ha sido procesado (para evitar bucles)
        if self._is_already_processed(message_data):
            logger.info(f"Mensaje {message_id} ya procesado, descartado para evitar bucles")
            return "no_action"
            
        # Verificar límites de interacción del tenant
        if not self.escalation_service.can_perform_interaction(tenant_id):
            logger.warning(f"Límite de interacciones excedido para tenant {tenant_id}")
            self.escalation_service.log_error(
                tenant_id, 
                "limit_exceeded", 
                {"message_id": message_id, "reason": "Interaction limit exceeded"}
            )
            return "no_action"
            
        # Registrar la interacción en el sistema de uso del tenant
        try:
            self.tenant_service.record_interaction(tenant_id)
        except Exception as e:
            logger.error(f"Error al registrar interacción para tenant {tenant_id}: {e}")
            # Registrar el error en el sistema de errores del tenant
            self.escalation_service.log_error(
                tenant_id, 
                "interaction_recording_failed", 
                {"message_id": message_id, "error": str(e)}
            )
            
        # Obtener reglas de escalación para el tenant
        logger.info(f"Buscando reglas de escalación para tenant: {tenant_id}")
        escalation_rules = self.escalation_service.list_escalation_rules_for_tenant(tenant_id)
        
        logger.info(f"Reglas encontradas para tenant {tenant_id}: {[(r.rule_id, r.rule_type.value, r.active, r.priority.level) for r in escalation_rules]}")
        
        # Filtrar solo reglas activas y ordenar por prioridad
        active_rules = [rule for rule in escalation_rules if rule.active]
        active_rules.sort(key=lambda r: r.priority.level, reverse=True)  # Mayor prioridad primero
        
        logger.info(f"Aplicando reglas de escalación para tenant {tenant_id}. Reglas activas encontradas: {len(active_rules)} de {len(escalation_rules)} totales")
        logger.info(f"Datos del mensaje: sender_email={sender_email}, tenant_id={tenant_id}, message_id={message_id}")
        # Aplicar reglas de escalación
        action_taken = "no_action"
        for rule in active_rules:
            logger.info(f"Evaluando regla {rule.rule_id} (tipo: {rule.rule_type.value}, acción: {rule.action_type.value}) para mensaje {message_id}")
            should_escalate = self._should_escalate(message_data, rule)
            logger.info(f"Resultado evaluación regla {rule.rule_id}: {should_escalate}")
            
            if should_escalate:
                logger.info(f"Regla {rule.rule_id} coincide. Ejecutando acción: {rule.action_type.value}")
                self._execute_escalation_action(rule, message_data, customer_id)
                # Registrar la acción de escalación
                self.escalation_service.log_escalation_action(
                    tenant_id, 
                    message_id, 
                    rule, 
                    rule.action_type.value, 
                    {"reason": "Rule applied", "rule_id": str(rule.rule_id)}
                )
                # Marcar conversación como escalada en lugar de enviar emails
                self._mark_conversation_as_escalated(message_data, rule)
                action_taken = rule.action_type.value
                break  # Solo aplicar la primera regla que coincida
            else:
                logger.info(f"Regla {rule.rule_id} no coincide, continuando con siguiente regla")
        
        if action_taken == "no_action":
            logger.info(f"Ninguna regla de escalación aplicada para mensaje {message_id}. La saga continuará para procesamiento por IA.")
        return action_taken

    def process_incoming_message_pre_ia(self, message_data: Dict[str, Any], customer_id: uuid.UUID) -> str:
        """
        Procesa reglas de escalación que NO requieren análisis de IA (domain, user).
        Se ejecuta ANTES del análisis de IA.
        """
        tenant_id = message_data.get('tenant_id')
        message_id = message_data.get('message_id')
        sender_email = message_data.get('sender_email', '')
        
        # Verificar si el mensaje es del propio usuario o una notificación del sistema
        if self._is_user_or_notification(sender_email, tenant_id):
            logger.info(f"Mensaje de {sender_email} descartado (auto-enviado o notificación del sistema)")
            return "no_action"
            
        # Verificar si el mensaje ya ha sido procesado
        if self._is_already_processed(message_data):
            logger.info(f"Mensaje {message_id} ya procesado, descartado para evitar bucles")
            return "no_action"
            
        # Verificar límites de interacción del tenant
        if not self.escalation_service.can_perform_interaction(tenant_id):
            logger.warning(f"Límite de interacciones excedido para tenant {tenant_id}")
            self.escalation_service.log_error(
                tenant_id, 
                "limit_exceeded", 
                {"message_id": message_id, "reason": "Interaction limit exceeded"}
            )
            return "no_action"
            
        # Registrar la interacción en el sistema de uso del tenant
        try:
            self.tenant_service.record_interaction(tenant_id)
        except Exception as e:
            logger.error(f"Error al registrar interacción para tenant {tenant_id}: {e}")
            self.escalation_service.log_error(
                tenant_id, 
                "interaction_recording_failed", 
                {"message_id": message_id, "error": str(e)}
            )
            
        # Obtener reglas de escalación para el tenant
        logger.info(f"Buscando reglas de escalación pre-IA para tenant: {tenant_id}")
        escalation_rules = self.escalation_service.list_escalation_rules_for_tenant(tenant_id)
        
        # Filtrar solo reglas activas que NO requieren IA (domain, user)
        pre_ia_rules = [rule for rule in escalation_rules if rule.active and rule.rule_type.value in ['domain', 'user']]
        pre_ia_rules.sort(key=lambda r: r.priority.level, reverse=True)  # Mayor prioridad primero
        
        logger.info(f"Aplicando reglas de escalación pre-IA para tenant {tenant_id}. Reglas encontradas: {len(pre_ia_rules)}")
        
        # Aplicar reglas de escalación pre-IA
        for rule in pre_ia_rules:
            logger.info(f"Evaluando regla pre-IA {rule.rule_id} (tipo: {rule.rule_type.value}, acción: {rule.action_type.value})")
            should_escalate = self._should_escalate(message_data, rule)
            logger.info(f"Resultado evaluación regla pre-IA {rule.rule_id}: {should_escalate}")
            
            if should_escalate:
                logger.info(f"Regla pre-IA {rule.rule_id} coincide. Ejecutando acción: {rule.action_type.value}")
                self._execute_escalation_action(rule, message_data, customer_id)
                self.escalation_service.log_escalation_action(
                    tenant_id, 
                    message_id, 
                    rule, 
                    rule.action_type.value, 
                    {"reason": "Pre-IA rule applied", "rule_id": str(rule.rule_id)}
                )
                self._mark_conversation_as_escalated(message_data, rule)
                return rule.action_type.value
            else:
                logger.info(f"Regla pre-IA {rule.rule_id} no coincide, continuando con siguiente regla")
        
        logger.info(f"Ninguna regla de escalación pre-IA aplicada para mensaje {message_id}. Continuando con análisis IA.")
        return "no_action"

    def process_incoming_message_post_ia(self, message_data: Dict[str, Any], customer_id: uuid.UUID) -> str:
        """
        Procesa reglas de escalación que requieren análisis de IA (message_reason).
        Se ejecuta DESPUÉS del análisis de IA.
        """
        tenant_id = message_data.get('tenant_id')
        message_id = message_data.get('message_id')
        ai_analysis = message_data.get('ai_analysis', {})
        
        # Obtener reglas de escalación para el tenant
        logger.info(f"Buscando reglas de escalación post-IA para tenant: {tenant_id}")
        escalation_rules = self.escalation_service.list_escalation_rules_for_tenant(tenant_id)
        
        # Filtrar solo reglas activas que requieren IA (message_reason)
        post_ia_rules = [rule for rule in escalation_rules if rule.active and rule.rule_type.value == 'message_reason']
        post_ia_rules.sort(key=lambda r: r.priority.level, reverse=True)  # Mayor prioridad primero
        
        logger.info(f"Aplicando reglas de escalación post-IA para tenant {tenant_id}. Reglas encontradas: {len(post_ia_rules)}")
        
        if not ai_analysis:
            logger.warning(f"No hay resultado de análisis IA disponible para evaluar reglas message_reason")
            return "no_action"
        
        # Aplicar reglas de escalación post-IA
        for rule in post_ia_rules:
            logger.info(f"Evaluando regla post-IA {rule.rule_id} (tipo: {rule.rule_type.value}, acción: {rule.action_type.value})")
            should_escalate = self._should_escalate_with_ai(message_data, rule, ai_analysis)
            logger.info(f"Resultado evaluación regla post-IA {rule.rule_id}: {should_escalate}")
            
            if should_escalate:
                logger.info(f"Regla post-IA {rule.rule_id} coincide. Ejecutando acción: {rule.action_type.value}")
                self._execute_escalation_action(rule, message_data, customer_id)
                self.escalation_service.log_escalation_action(
                    tenant_id, 
                    message_id, 
                    rule, 
                    rule.action_type.value, 
                    {"reason": "Post-IA rule applied", "rule_id": str(rule.rule_id), "ai_analysis": ai_analysis}
                )
                self._mark_conversation_as_escalated(message_data, rule)
                return rule.action_type.value
            else:
                logger.info(f"Regla post-IA {rule.rule_id} no coincide, continuando con siguiente regla")
        
        logger.info(f"Ninguna regla de escalación post-IA aplicada para mensaje {message_id}. Continuando con generación de respuesta.")
        return "no_action"

    def _is_user_or_notification(self, sender_email: str, tenant_id: str) -> bool:
        """
        Verifica si el correo es del propio tenant o una notificación del sistema.
        """
        if not sender_email:
            return False

        # 1. Verificar si es un correo de notificación del sistema
        default_notification_email = getattr(settings, "DEFAULT_TENANT_NOTIFICATION_EMAIL", None)
        if sender_email == default_notification_email:
            return True

        # 2. Verificar si el remitente es uno de los canales de correo del propio tenant
        try:
            tenant_channel_emails = set(
                ChannelModel.objects.filter(
                    tenant_id=tenant_id, type="EMAIL"
                ).values_list("configuration__user_email", flat=True)
            )
            if sender_email in tenant_channel_emails:
                return True
        except Exception as e:
            logger.error(f"Error al verificar los correos del canal del tenant {tenant_id}: {e}")
            # Si hay un error en la consulta, es más seguro no descartar el correo
            return False
            
        return False

    def _is_already_processed(self, message_data: Dict[str, Any]) -> bool:
        """
        Verifica si el mensaje ya ha sido procesado para evitar bucles.
        
        Args:
            message_data: Diccionario con los datos del mensaje
            
        Returns:
            bool: True si ya fue procesado, False en caso contrario
        """
        # Verificar si el mensaje tiene el header que indica que fue procesado
        headers = message_data.get('headers', {})
        return headers.get('X-Processed-By') == 'tuapp'

    def _should_escalate(self, message_data: Dict[str, Any], rule: EscalationRule) -> bool:
        """
        Determina si un mensaje debe ser escalado según una regla específica.
        
        Args:
            message_data: Diccionario con los datos del mensaje
            rule: Regla de escalación a aplicar
            
        Returns:
            bool: True si debe ser escalado, False en caso contrario
        """
        # Verificar que la regla esté activa
        if not rule.active:
            logger.debug(f"Regla {rule.rule_id} está inactiva, saltando")
            return False
            
        conditions = rule.conditions or []
        sender_email = message_data.get('sender_email', '')
        message_content = message_data.get('content', '')
        
        logger.debug(f"Evaluando regla {rule.rule_id} de tipo {rule.rule_type.value} para sender: {sender_email}")

        if rule.rule_type.value == 'domain':
            if not sender_email or '@' not in sender_email:
                logger.debug(f"Email inválido para regla de dominio: {sender_email}")
                return False
                
            domain = sender_email.split('@')[-1].lower()
            allowed_domains = [cond.get('value', '').lower() for cond in conditions 
                             if cond.get('field') == 'domain' and cond.get('value')]
            
            logger.debug(f"Dominio del sender: {domain}, dominios permitidos: {allowed_domains}")
            return domain in allowed_domains
            
        elif rule.rule_type.value == 'user':
            if not sender_email:
                logger.debug(f"Email vacío para regla de usuario")
                return False
                
            allowed_emails = [cond.get('value', '').lower() for cond in conditions 
                            if cond.get('field') == 'user_email' and cond.get('value')]
            
            logger.debug(f"Email del sender: {sender_email.lower()}, emails permitidos: {allowed_emails}")
            return sender_email.lower() in allowed_emails
            
        elif rule.rule_type.value == 'message_reason':
            if not message_content:
                logger.debug(f"Contenido de mensaje vacío para regla de razón")
                return False
                
            message_content_lower = message_content.lower()
            keywords = [cond.get('value', '').lower() for cond in conditions 
                       if cond.get('field') == 'keyword' and cond.get('value')]
            
            logger.debug(f"Buscando keywords {keywords} en contenido del mensaje")
            
            for keyword in keywords:
                if keyword and keyword in message_content_lower:
                    logger.debug(f"Keyword '{keyword}' encontrada en el mensaje")
                    return True
            
            return False
            
        logger.warning(f"Tipo de regla no reconocido: {rule.rule_type.value}")
        return False

    def _should_escalate_with_ai(self, message_data: Dict[str, Any], rule: EscalationRule, ai_analysis: Dict[str, Any]) -> bool:
        """
        Determina si un mensaje debe ser escalado según una regla específica usando el análisis de IA.
        Específicamente diseñado para reglas de tipo 'message_reason'.
        
        Args:
            message_data: Diccionario con los datos del mensaje
            rule: Regla de escalación a aplicar
            ai_analysis: Resultado del análisis de IA
            
        Returns:
            bool: True si debe ser escalado, False en caso contrario
        """
        # Verificar que la regla esté activa
        if not rule.active:
            logger.debug(f"Regla {rule.rule_id} está inactiva, saltando")
            return False
            
        if rule.rule_type.value != 'message_reason':
            logger.warning(f"_should_escalate_with_ai solo debe usarse para reglas message_reason, recibido: {rule.rule_type.value}")
            return False
            
        conditions = rule.conditions or []
        
        logger.info(f"Evaluando regla post-IA {rule.rule_id} de tipo {rule.rule_type.value}")
        logger.info(f"Análisis de IA recibido: {ai_analysis}")
        
        # Extraer la razón/intención del análisis de IA
        ai_reason = None
        ai_intent = None
        ai_category = None
        
        # Intentar diferentes campos comunes en el análisis de IA
        if isinstance(ai_analysis, dict):
            ai_reason = ai_analysis.get('reason', '').lower()
            ai_intent = ai_analysis.get('intent', '').lower() 
            ai_category = ai_analysis.get('category', '').lower()
            ai_classification = ai_analysis.get('classification', '').lower()
            
            # También buscar en campos anidados
            if 'result' in ai_analysis:
                result = ai_analysis['result']
                if isinstance(result, dict):
                    ai_reason = ai_reason or result.get('reason', '').lower()
                    ai_intent = ai_intent or result.get('intent', '').lower()
                    ai_category = ai_category or result.get('category', '').lower()
                    ai_classification = ai_classification or result.get('classification', '').lower()
        
        # Combinar todos los campos de IA en una sola cadena para buscar
        ai_content = f"{ai_reason} {ai_intent} {ai_category} {ai_classification}".strip().lower()
        
        logger.info(f"Contenido extraído del análisis IA: '{ai_content}'")
        
        # Obtener las keywords de las condiciones de la regla
        # Buscar en diferentes campos posibles: 'keyword', 'message_text', etc.
        keywords = [cond.get('value', '').lower() for cond in conditions 
                   if cond.get('field') in ['keyword', 'message_text'] and cond.get('value')]
        
        logger.info(f"Buscando keywords {keywords} en análisis de IA")
        logger.info(f"Condiciones de la regla completas: {conditions}")
        
        # Verificar si alguna keyword coincide con el análisis de IA
        for keyword in keywords:
            if keyword and keyword in ai_content:
                logger.info(f"Keyword '{keyword}' encontrada en análisis IA: '{ai_content}'")
                return True
        
        logger.debug(f"Ninguna keyword encontrada en análisis IA")
        return False

    def _execute_escalation_action(self, rule: EscalationRule, message_data: Dict[str, Any], customer_id: uuid.UUID) -> None:
        """
        Ejecuta la acción de escalación definida en la regla.
        1. Crea un caso de escalación en la BD.
        2. Publica un evento para reenviar el email si es necesario.
        """
        action_type = rule.action_type.value
        tenant_id = message_data.get('tenant_id')
        message_id = message_data.get('message_id')
        conversation_id = message_data.get('conversation_id')
        
        logger.info(f"Ejecutando acción de escalación '{action_type}' para mensaje {message_id}")
        
        # 1. Crear caso de escalación en la base de datos
        try:
            escalation_case = EscalationCaseModel.objects.create(
                tenant_id=uuid.UUID(tenant_id) if isinstance(tenant_id, str) else tenant_id,
                conversation_id=uuid.UUID(conversation_id) if isinstance(conversation_id, str) else conversation_id,
                reason=f"{rule.rule_type.value}_{action_type}",
                status="pending",
                assigned_agent_id=None
            )
            logger.info(f"Caso de escalación {escalation_case.id} creado exitosamente.")
        except Exception as e:
            logger.info(f"Error al crear caso de escalación: {e}", exc_info=True)
            # Continuar para intentar enviar el email de todas formas
        
        # 2. Si la acción es reenviar, publicar evento para enviar email de escalación
        if action_type in ['forward', 'respond_and_forward'] and rule.forward_email:
            logger.info(f"Preparando email de escalación para reenviar a {rule.forward_email}")
            
            original_sender = message_data.get('sender_email', 'desconocido')
            original_subject = message_data.get('subject', 'Sin Asunto')
            original_content = message_data.get('content', '')
            
            forward_content = f"""--- Correo Original de: {original_sender} ---
--- Asunto: {original_subject} ---

{original_content}"""

            escalation_event = EscalationMessage(
                tenant_id=tenant_id,
                original_message_id=message_id,
                recipient=rule.forward_email,
                subject=f"Correo Escalado: {original_subject}",
                content=forward_content,
                escalation_rule_id=rule.rule_id
            )
            
            try:
                EventBus.publish(escalation_event)
                logger.info(f"Evento EscalationMessage publicado para reenviar a {rule.forward_email}")
            except Exception as e:
                logger.error(f"Error al publicar evento EscalationMessage: {e}", exc_info=True)

        # 3. Si la acción es responder, encolar tarea para enviar respuesta automática
        if action_type in ['respond', 'respond_and_forward']:
            reply_content = rule.reply_template
            if not reply_content:
                reply_content = "Gracias por tu correo. Hemos recibido tu mensaje y un miembro de nuestro equipo se pondrá en contacto contigo a la brevedad."
                logger.info(f"No se encontró plantilla de respuesta para la regla {rule.rule_id}. Usando respuesta genérica.")

            # Validar y normalizar IDs requeridos por ChannelApplicationService
            raw_tenant_id = tenant_id
            raw_channel_id = message_data.get('channel_id')
            raw_conversation_id = conversation_id

            # Si falta channel_id, intentar derivarlo desde la conversación
            if not raw_channel_id and raw_conversation_id:
                try:
                    conv = ConversationModel.objects.filter(
                        id=uuid.UUID(raw_conversation_id) if isinstance(raw_conversation_id, str) else raw_conversation_id
                    ).only('channel_id').first()
                    if conv and getattr(conv, 'channel_id', None):
                        raw_channel_id = conv.channel_id
                        logger.info(f"Derivado channel_id {raw_channel_id} desde conversación {raw_conversation_id}")
                    else:
                        logger.warning(f"No fue posible derivar channel_id desde conversación {raw_conversation_id}")
                except Exception as e:
                    logger.warning(f"Error derivando channel_id desde conversación {raw_conversation_id}: {e}")

            # Intentar castear a UUIDs válidos
            try:
                tenant_uuid = uuid.UUID(raw_tenant_id) if isinstance(raw_tenant_id, str) else raw_tenant_id
            except Exception:
                logger.warning(f"tenant_id inválido para respuesta automática: {raw_tenant_id}")
                tenant_uuid = None

            try:
                channel_uuid = uuid.UUID(raw_channel_id) if isinstance(raw_channel_id, str) else raw_channel_id
            except Exception:
                logger.warning(f"channel_id inválido o ausente para respuesta automática: {raw_channel_id}")
                channel_uuid = None

            try:
                conversation_uuid = uuid.UUID(raw_conversation_id) if isinstance(raw_conversation_id, str) else raw_conversation_id
            except Exception:
                logger.warning(f"conversation_id inválido para respuesta automática: {raw_conversation_id}")
                conversation_uuid = None

            # Validar presencia mínima requerida
            if not all([tenant_uuid, channel_uuid, conversation_uuid, customer_id]):
                logger.warning(
                    "No se puede encolar respuesta automática por datos incompletos",
                )
                logger.warning(
                    f"tenant_id={tenant_uuid}, channel_id={channel_uuid}, conversation_id={conversation_uuid}, customer_id={customer_id}"
                )
                return

            logger.info(
                f"Encolando respuesta automática: tenant={tenant_uuid}, channel={channel_uuid}, conv={conversation_uuid}, customer={customer_id}, len={len(reply_content)}"
            )

            try:
                # Crear un objeto de evento compatible para encolar la tarea
                EventLike = type('Event', (), {
                    'tenant_id': tenant_uuid,
                    'channel_id': channel_uuid,
                    'customer_id': customer_id,
                    'conversation_id': conversation_uuid,
                    'response_content': reply_content
                })

                # Se necesita un saga_id para la tarea, generamos uno temporalmente
                temp_saga_id = uuid.uuid4()

                self.channel_service.send_message_for_saga(
                    saga_id=temp_saga_id,
                    event=EventLike
                )
                logger.info("Respuesta automática encolada correctamente")
            except Exception as e:
                logger.error(
                    f"Error al encolar la tarea de respuesta automática (tenant={tenant_uuid}, channel={channel_uuid}, conv={conversation_uuid}): {e}",
                    exc_info=True
                )

    def _mark_conversation_as_escalated(self, message_data: Dict[str, Any], rule: EscalationRule) -> None:
        """
        Marca la conversación como escalada en lugar de enviar emails de notificación.
        
        Args:
            message_data: Diccionario con los datos del mensaje
            rule: Regla de escalación aplicada
        """
        conversation_id = message_data.get('conversation_id')
        tenant_id = message_data.get('tenant_id')
        
        if not conversation_id:
            logger.warning(f"No se encontró conversation_id para marcar como escalada")
            return
            
        try:
            # Buscar y actualizar la conversación
            conversation = ConversationModel.objects.filter(
                id=uuid.UUID(conversation_id) if isinstance(conversation_id, str) else conversation_id,
                tenant_id=uuid.UUID(tenant_id) if isinstance(tenant_id, str) else tenant_id
            ).first()
            
            if conversation:
                conversation.state = "escalated"
                conversation.save()
                logger.info(f"Conversación {conversation_id} marcada como escalada por regla {rule.rule_id}")
            else:
                logger.warning(f"No se encontró conversación {conversation_id} para tenant {tenant_id}")
                
        except Exception as e:
            logger.error(f"Error al marcar conversación como escalada: {e}", exc_info=True)

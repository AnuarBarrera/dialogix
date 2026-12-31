from core.shared.models import Saga, SagaStatus
from core.shared.events import (
    ConversationStarted, MessageAdded, MessageAnalysisCompleted, 
    ResponseGenerated, MessageSentToChannel, SagaStepFailed
)
from core.shared.event_bus import EventBus, register_handler
from core.ai_processing.application.services import AIProcessingApplicationService
from core.channel_integration.application.services import ChannelApplicationService
from core.channel_integration.infrastructure.factories import ChannelAdapterFactory
from core.channel_integration.infrastructure.repositories import DjangoChannelRepository, DjangoCustomerRepository
from core.tenant_management.infrastructure.repositories import DjangoTenantRepository, DjangoErrorInteractionRepository
from core.tenant_management.application.services import TenantApplicationService
from core.routing_escalation.application.message_processing_service import MessageProcessingService
from core.routing_escalation.application.escalation_services import EscalationApplicationService
from core.routing_escalation.infrastructure.repositories import DjangoEscalationRuleRepository, DjangoEscalationLogRepository
import logging

logger = logging.getLogger(__name__)

class MessageProcessingSagaOrchestrator:
    SAGA_NAME = "MessageProcessingSaga"

    def __init__(self):
        # Initialize repositories once
        self.tenant_repo = DjangoTenantRepository()
        self.channel_repo = DjangoChannelRepository()
        self.customer_repo = DjangoCustomerRepository()
        self.error_interaction_repo = DjangoErrorInteractionRepository()
        self.escalation_rule_repo = DjangoEscalationRuleRepository()
        self.escalation_action_repo = DjangoEscalationLogRepository()
        
        self.channel_adapter_factory = ChannelAdapterFactory()
        self.tenant_service = TenantApplicationService(self.tenant_repo)
        
        # Initialize services that depend on other services
        self.channel_service = ChannelApplicationService(
            factory=self.channel_adapter_factory,
            repository=self.channel_repo,
            customer_repository=self.customer_repo,
            tenant_application_service=self.tenant_service
        )
        self.escalation_service = EscalationApplicationService(
            rule_repository=self.escalation_rule_repo,
            log_repository=self.escalation_action_repo,
            tenant_repository=self.tenant_repo,
            error_repository=self.error_interaction_repo
        )
        self.message_processing_service = MessageProcessingService(
            escalation_service=self.escalation_service,
            channel_service=self.channel_service,
            tenant_service=self.tenant_service,
            error_repository=self.error_interaction_repo
        )

    def handle_new_message(self, event: [ConversationStarted, MessageAdded]):
        """
        Handles both new conversations and new messages in existing conversations.
        """
        logger.info(f"SAGA: Received {type(event).__name__} for conversation {event.conversation_id}. Starting saga.")
        
        content = event.initial_message_content if isinstance(event, ConversationStarted) else event.content
        
        # --- Pre-IA Escalation Check (solo para reglas que no requieren análisis de IA) ---
        try:
            customer = self.customer_repo.find_by_id(event.customer_id)
            sender_email = customer.contact_info[0].value if customer and customer.contact_info else ""

            message_data = {
                "message_id": str(event.message_id),
                "tenant_id": str(event.tenant_id),
                "conversation_id": str(event.conversation_id),
                "content": content,
                "sender_email": sender_email,
                "subject": self._extract_subject_from_content(content),
                "headers": {},  # Placeholder for now
            }
            
            # Solo procesar reglas que no requieren análisis de IA (domain, user)
            action_taken = self.message_processing_service.process_incoming_message_pre_ia(message_data, event.customer_id)
            
            if action_taken != "no_action":
                logger.info(f"Message {event.message_id} was handled by a pre-IA escalation rule ({action_taken}). Saga will not proceed.")
                return
        except Exception as e:
            logger.error(f"SAGA: Error during pre-IA escalation check for message {event.message_id}: {e}", exc_info=True)
            return
            
        # Check usage limits before continuing
        if not self.tenant_service.can_perform_interaction(event.tenant_id):
            logger.warning(f"Tenant {event.tenant_id} has exceeded their usage limit. Saga will not proceed.")
            return

        try:
            if Saga.objects.filter(context__conversation_id=str(event.conversation_id), status=SagaStatus.PROCESSING.name).exists():
                logger.info(f"SAGA: An active saga for conversation {event.conversation_id} already exists. Ignoring event.")
                return

            saga = Saga.objects.create(
                name=self.SAGA_NAME,
                status=SagaStatus.PROCESSING.name,
                context={
                    "conversation_id": str(event.conversation_id),
                    "tenant_id": str(event.tenant_id),
                    "customer_id": str(event.customer_id),
                    "channel_id": str(event.channel_id),
                    "message_id": str(event.message_id),
                    "original_message": content,
                    "message_data": message_data,  # Guardar para usar después del análisis IA
                    "history": [f"Saga started for conversation {event.conversation_id} from message {event.message_id}"]
                }
            )
            logger.info(f"SAGA: Saga {saga.id} created. Triggering AI analysis.")
            self.execute_ai_analysis(saga, event)
        except Exception as e:
            logger.error(f"SAGA ERROR: An unexpected error occurred in handle_new_message: {e}", exc_info=True)

    def _extract_subject_from_content(self, content: str) -> str:
        if not content:
            return ""
        lines = content.strip().split('\n')
        for line in lines:
            if line.lower().startswith('subject:'):
                return line[len('subject:'):].strip()
        return ""

    def execute_ai_analysis(self, saga: Saga, event: [ConversationStarted, MessageAdded]):
        logger.info("SAGA: Inside execute_ai_analysis.")
        try:
            saga.context['history'].append("Executing AI analysis")
            saga.save()
            
            content = event.initial_message_content if isinstance(event, ConversationStarted) else event.content
            
            analysis_event_data = {
                "conversation_id": event.conversation_id,
                "message_id": event.message_id,
                "initial_message_content": content,
                "customer_id": event.customer_id,
                "channel_id": event.channel_id,
                "tenant_id": event.tenant_id,
            }
            
            ai_service = AIProcessingApplicationService(self.tenant_repo, self.tenant_service, self.error_interaction_repo)
            ai_service.analyze_message_for_saga(saga.id, type('Event', (), analysis_event_data))
            logger.info("SAGA: Call to analyze_message_for_saga completed.")
        except Exception as e:
            logger.error(f"SAGA ERROR: An unexpected error occurred in execute_ai_analysis: {e}", exc_info=True)

    def handle_analysis_completed(self, event: MessageAnalysisCompleted):
        logger.info(f"SAGA: Received MessageAnalysisCompleted for conversation {event.conversation_id}")
        try:
            saga = Saga.objects.get(context__conversation_id=str(event.conversation_id), status=SagaStatus.PROCESSING.name)
            
            saga.context['history'].append("AI analysis completed. Checking post-IA escalation rules.")
            saga.context['analysis'] = event.analysis_result
            saga.save()

            # --- Post-IA Escalation Check (para reglas message_reason) ---
            try:
                message_data = saga.context.get('message_data')
                if message_data:
                    # Agregar el resultado del análisis de IA al message_data
                    message_data['ai_analysis'] = event.analysis_result
                    customer_id = saga.context.get('customer_id')
                    
                    # Procesar reglas que requieren análisis de IA
                    action_taken = self.message_processing_service.process_incoming_message_post_ia(message_data, customer_id)
                    
                    if action_taken != "no_action":
                        logger.info(f"Message {saga.context.get('message_id')} was handled by a post-IA escalation rule ({action_taken}). Saga will end.")
                        saga.context['history'].append(f"Post-IA escalation rule applied: {action_taken}")
                        saga.status = SagaStatus.COMPLETED.name
                        saga.save()
                        return
            except Exception as e:
                logger.error(f"SAGA: Error during post-IA escalation check: {e}", exc_info=True)
                # Continue with normal flow on error

            saga.context['history'].append("No post-IA escalation rules applied. Generating response.")
            saga.save()

            ai_service = AIProcessingApplicationService(self.tenant_repo, self.tenant_service, self.error_interaction_repo)
            ai_service.generate_response_for_saga(saga.id, event)
            logger.info("SAGA: Call to generate_response_for_saga completed.")
        except Saga.DoesNotExist:
            logger.error(f"SAGA ERROR: Could not find a saga for conversation_id {event.conversation_id}")
        except Exception as e:
            logger.error(f"SAGA ERROR: An unexpected error in handle_analysis_completed: {e}", exc_info=True)

    def handle_response_generated(self, event: ResponseGenerated):
        logger.info(f"SAGA: Received ResponseGenerated for conversation {event.conversation_id}")
        try:
            saga = Saga.objects.get(context__conversation_id=str(event.conversation_id), status=SagaStatus.PROCESSING.name)
            
            saga.context['history'].append("Response generated. Sending to channel.")
            saga.context['response'] = event.response_content
            saga.save()
            
            channel_service = ChannelApplicationService(
                factory=self.channel_adapter_factory,
                repository=self.channel_repo,
                customer_repository=self.customer_repo,
                tenant_application_service=self.tenant_service
            )
            
            channel_service.send_message_for_saga(saga.id, event)
            logger.info("SAGA: Call to send_message_for_saga completed.")
        except Saga.DoesNotExist:
            logger.error(f"SAGA ERROR: Could not find a saga for conversation_id {event.conversation_id}")
        except Exception as e:
            logger.error(f"SAGA ERROR: An unexpected error in handle_response_generated: {e}", exc_info=True)

    def handle_message_sent(self, event: MessageSentToChannel):
        try:
            saga = Saga.objects.exclude(
                status__in=[SagaStatus.COMPLETED.name, SagaStatus.FAILED.name]
            ).get(context__conversation_id=str(event.conversation_id))
            
            saga.context['history'].append("Message sent to channel. Saga completed.")
            saga.status = SagaStatus.COMPLETED.name
            saga.save()
            logger.info(f"Saga {saga.id} completed successfully.")
        except Saga.DoesNotExist:
            logger.warning(f"Saga for conversation {event.conversation_id} not found or already completed.")
        except Saga.MultipleObjectsReturned:
            logger.error(f"CRITICAL: Found multiple active sagas for conversation {event.conversation_id}. Manual intervention required.")
        except Exception as e:
            logger.error(f"An unexpected error in handle_message_sent: {e}", exc_info=True)

    def handle_step_failure(self, event: SagaStepFailed):
        saga = Saga.objects.filter(id=event.saga_id).first()
        if not saga:
            logger.warning(f"Saga with ID {event.saga_id} not found. A step may have failed for a process not managed by a persistent saga (e.g., an auto-reply). Error: {event.error}")
            return
            
        saga.context['history'].append(f"Step {event.step_name} failed: {event.error}")
        saga.status = SagaStatus.FAILED.name
        saga.save()
        logger.error(f"Saga {saga.id} failed at step {event.step_name}.")

def register_saga_handlers():
    orchestrator = MessageProcessingSagaOrchestrator()
    register_handler(ConversationStarted, orchestrator.handle_new_message)
    register_handler(MessageAdded, orchestrator.handle_new_message)
    register_handler(MessageAnalysisCompleted, orchestrator.handle_analysis_completed)
    register_handler(ResponseGenerated, orchestrator.handle_response_generated)
    register_handler(MessageSentToChannel, orchestrator.handle_message_sent)
    register_handler(SagaStepFailed, orchestrator.handle_step_failure)

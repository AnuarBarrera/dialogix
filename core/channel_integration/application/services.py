import uuid
import django_rq
import logging
from dataclasses import asdict
from django.conf import settings
from ..infrastructure.factories import ChannelAdapterFactory
from ..infrastructure.repositories import (
    DjangoChannelRepository,
    DjangoCustomerRepository,
)
from ..domain.repositories import ChannelRepository, CustomerRepository
from ..domain.entities import Channel, Customer
from ..domain.value_objects import ChannelType, ChannelConfiguration, ContactInfo
from core.channel_integration.application.dtos import (
    ConnectChannelDTO,
    IdentifyCustomerDTO,
    ChannelDTO,
    CustomerDTO,
)
from core.shared.event_bus import EventBus
from core.shared.events import MessageSentToChannel, MessageAdded, SagaStepFailed
from core.tenant_management.application.services import TenantApplicationService
from core.shared.models import SagaStatus
from django.utils import timezone
from email.utils import parseaddr
from ..infrastructure.models import ChannelModel
from ..infrastructure.adapters import GmailAdapter
from core.tenant_management.infrastructure.repositories import (
    DjangoErrorInteractionRepository,
    DjangoTenantRepository,
)
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)


def send_message_task(
    saga_id, channel_id, customer_id, response_content, conversation_id
):
    """
    This task is executed asynchronously by an RQ worker.
    It handles the logic of sending a message through the correct channel adapter.
    """
    print(f"RQ Worker: Starting send_message_task for conversation {conversation_id}")
    # Dependencies are instantiated here to ensure they are fresh for the worker process
    factory = ChannelAdapterFactory()
    channel_repository = DjangoChannelRepository()
    customer_repository = DjangoCustomerRepository()
    error_interaction_repo = DjangoErrorInteractionRepository()

    def publish_failure(error_message, step_name="send_message_task"):
        EventBus.publish(
            SagaStepFailed(saga_id=saga_id, step_name=step_name, error=error_message)
        )
        logger.error(
            f"RQ Worker: Published SagaStepFailed for saga {saga_id}: {error_message}"
        )

    # --- Find Customer Email ---
    customer = customer_repository.find_by_id(customer_id)
    recipient_email = None
    if customer and customer.contact_info:
        for info in customer.contact_info:
            if isinstance(info.value, str) and "@" in info.value:
                recipient_email = info.value
                break

    if not recipient_email:
        error_msg = f"Customer {customer_id} not found or has no valid email address in contact_info."
        print(f"RQ Worker ERROR: {error_msg}")
        publish_failure(error_msg)
        return
    # --- End Find Customer ---

    channel = channel_repository.find_by_id(channel_id)
    if not channel:
        error_msg = f"Channel with id {channel_id} not found."
        print(f"RQ Worker ERROR: {error_msg}")
        publish_failure(error_msg)
        return

    try:
        adapter = factory.create_adapter(channel.type.value)
        print(f"RQ Worker: Found adapter for channel type {channel.type.value}")
    except ValueError as e:
        error_msg = f"Error creating adapter: {e}"
        print(f"RQ Worker ERROR: {error_msg}")
        publish_failure(error_msg)
        return

    try:
        print(
            f"RQ Worker: Attempting to send message to {recipient_email} via adapter."
        )
        result = adapter.send_message(
            recipient=recipient_email,
            message=response_content,
            config=channel.credentials,
        )
        print(f"RQ Worker: Adapter send_message result: {result}")
    except Exception as e:
        error_msg = f"An exception occurred while sending message: {e}"
        print(f"RQ Worker ERROR: {error_msg}")
        publish_failure(error_msg)
        return

    # Publish a success event
    sent_event = MessageSentToChannel(
        conversation_id=conversation_id,
        message_id=uuid.uuid4(),
        channel_id=channel_id,
        tenant_id=channel.tenant_id,
        delivery_status=result.get("status", "success"),
    )
    EventBus.publish(sent_event)
    print(
        f"RQ Worker: Successfully published MessageSentToChannel event for conversation {conversation_id}"
    )


class ChannelApplicationService:
    def __init__(
        self,
        factory: ChannelAdapterFactory,
        repository: ChannelRepository,
        customer_repository: CustomerRepository,
        tenant_application_service: TenantApplicationService,
    ):
        self.factory = factory
        self.repository = repository
        self.customer_repository = customer_repository
        self.tenant_application_service = tenant_application_service

    def connect_channel(self, dto: ConnectChannelDTO) -> ChannelDTO:
        channel = Channel(
            id=uuid.uuid4(),
            tenant_id=dto.tenant_id,
            type=ChannelType(dto.channel_type),
            configuration=ChannelConfiguration(
                api_key=dto.api_key, api_secret=dto.api_secret
            ),
            is_active=True,
        )
        self.repository.save(channel)
        return ChannelDTO(
            id=channel.id,
            tenant_id=channel.tenant_id,
            type=channel.type.value,
            is_active=channel.is_active,
        )

    def send_message_for_saga(self, saga_id: uuid.UUID, event):
        """
        This method no longer sends the message directly.
        Instead, it enqueues a background job for RQ to process.
        """
        # --- Usage Limit Check ---
        can_interact = self.tenant_application_service.can_perform_interaction(
            event.tenant_id
        )
        if not can_interact:
            logger.warning(
                f"Tenant {event.tenant_id} has exceeded their usage limit. Message not sent."
            )
            # Optionally, publish an event indicating the block
            EventBus.publish(
                SagaStepFailed(
                    saga_id=saga_id,
                    step_name="usage_limit_check",
                    error=f"Tenant {event.tenant_id} has exceeded their usage limit. Message not sent.",
                )
            )
            return
        # --- End Usage Limit Check ---

        print(
            f"ChannelApplicationService: Enqueuing send_message_task for conversation {event.conversation_id}"
        )
        queue = django_rq.get_queue("default")
        queue.enqueue(
            send_message_task,
            job_id=f"send_message-{saga_id}",
            meta={"tenant_id": event.tenant_id},
            saga_id=saga_id,
            channel_id=event.channel_id,
            customer_id=event.customer_id,
            response_content=event.response_content,
            conversation_id=event.conversation_id,
        )
        print(f"ChannelApplicationService: Task enqueued successfully.")


class CustomerApplicationService:
    def __init__(self, customer_repository: CustomerRepository):
        self.customer_repository = customer_repository

    def identify_customer(self, dto: IdentifyCustomerDTO) -> CustomerDTO:
        customer = self.customer_repository.find_by_contact(
            dto.tenant_id, dto.contact_value
        )
        if not customer:
            customer = Customer(
                id=uuid.uuid4(),
                tenant_id=dto.tenant_id,
                name=dto.name,
                contact_info=[ContactInfo(dto.contact_value)],
            )
            self.customer_repository.save(customer)

        return CustomerDTO(
            id=customer.id,
            tenant_id=customer.tenant_id,
            name=customer.name,
            contact_info=[c.value for c in customer.contact_info],
        )


def process_gmail_notification_task(email_address: str, history_id: str):
    """
    This task is executed asynchronously by an RQ worker.
    It handles the logic of fetching new emails from Gmail and publishing events.
    """
    logger = logging.getLogger(__name__)
    logger.info(
        f"RQ Worker: Starting process_gmail_notification_task for {email_address} with historyId {history_id}"
    )

    try:
        # Find the channel associated with this email to get credentials
        # First try to find a channel that should process this historyId
        # (historyId is greater than the channel's last_history_id)
        channel_models = ChannelModel.objects.filter(
            configuration__user_email=email_address, is_active=True
        ).all()
        
        if not channel_models:
            logger.error(
                f"RQ Worker: No active channel found for email: {email_address}"
            )
            return
        
        # Find the channel that should process this historyId
        # The correct channel is the one where this historyId > last_history_id
        channel_model = None
        for channel in channel_models:
            channel_last_history = channel.last_history_id
            try:
                if channel_last_history and int(history_id) > int(channel_last_history):
                    # Check for giant gap in historyId (more than 1000 messages)
                    history_gap = int(history_id) - int(channel_last_history)
                    logger.info(f"RQ Worker: DEBUG - History gap calculation: {history_gap} messages (from {channel_last_history} to {history_id})")
                    if history_gap > 1000:
                        logger.warning(
                            f"RQ Worker: Giant history gap detected for channel {channel.id}. "
                            f"Gap: {history_gap} messages (from {channel_last_history} to {history_id}). "
                            f"Skipping gap and updating to current historyId to prevent massive processing."
                        )
                        # Update last_history_id to current historyId to skip the gap
                        channel.last_history_id = history_id
                        channel.save()
                        logger.info(f"RQ Worker: Updated channel {channel.id} last_history_id to {history_id}. Gap skipped.")
                        return  # Skip processing this massive gap
                    
                    channel_model = channel
                    logger.info(f"RQ Worker: Found channel {channel.id} for tenant {channel.tenant_id} that should process historyId {history_id} (last: {channel_last_history})")
                    break
                elif not channel_last_history:
                    # If no last_history_id, this channel could process it
                    channel_model = channel
                    logger.info(f"RQ Worker: Found channel {channel.id} for tenant {channel.tenant_id} with no last_history_id, using it for historyId {history_id}")
                    break
            except (ValueError, TypeError) as e:
                logger.error(f"RQ Worker: Error comparing historyIds for channel {channel.id}: {e}")
        
        if not channel_model:
            logger.info(
                f"RQ Worker: No channel needs to process historyId {history_id} for email {email_address}. All channels are up to date."
            )
            return

        logger.info(
            f"RQ Worker: Found active channel {channel_model.id} for {email_address} with last_history_id: {channel_model.last_history_id}"
        )

        # Initialize adapter and credentials for Gmail API calls
        adapter = GmailAdapter()
        credentials = adapter._create_credentials_from_config(channel_model.credentials)
        if not credentials or not credentials.valid:
            logger.error(
                "RQ Worker: Invalid Gmail credentials for channel {channel_model.id}."
            )
            return
        service = build("gmail", "v1", credentials=credentials)

        # Use the last known history ID to get changes since that point.
        start_history_id = channel_model.last_history_id
        if not start_history_id:
            logger.error(
                f"RQ Worker: Channel {channel_model.id} is missing last_history_id. Cannot fetch history."
            )
            return

        new_messages = adapter.get_new_messages(
            start_history_id, config=channel_model.credentials
        )

        if new_messages.get("status") != "success":
            logger.error(
                f"RQ Worker: Failed to fetch new messages from Gmail. Details: {new_messages.get('details')}"
            )
            # Optionally, re-enqueue with a delay
            return

        message_count = len(new_messages.get('data', []))
        logger.info(f"RQ Worker: Fetched {message_count} new message(s) from adapter.")
        
        # Protect against massive message processing in single task
        MAX_MESSAGES_PER_TASK = 100
        if message_count > MAX_MESSAGES_PER_TASK:
            logger.warning(
                f"RQ Worker: Too many messages to process in single task ({message_count}). "
                f"Limiting to {MAX_MESSAGES_PER_TASK} messages to prevent timeout. "
                f"Remaining messages will be processed in subsequent webhook notifications."
            )
            # Process only the first N messages and let subsequent webhooks handle the rest
            new_messages['data'] = new_messages['data'][:MAX_MESSAGES_PER_TASK]

        if new_messages.get("data"):
            # Get the default notification email
            default_notification_email = getattr(
                settings, "DEFAULT_TENANT_NOTIFICATION_EMAIL", "admin@example.com"
            )
            
            # List of system notification emails to filter out
            system_notification_emails = {
                default_notification_email,
                getattr(settings, "DEFAULT_FROM_EMAIL", None),  # System notification sender
                "admin@example.com",  # Fallback default
                channel_model.configuration.get('user_email')  # Add the channel's own email to prevent loops
            }
            # Remove None values
            system_notification_emails = {email for email in system_notification_emails if email}

            customer_repo = DjangoCustomerRepository()
            customer_service = CustomerApplicationService(customer_repo)

            for message_detail in new_messages.get("data", []):
                # Verificar si es un email de escalamiento y descartarlo
                if message_detail.get("escalation_header") == 'true':
                    logger.info(
                        f"RQ Worker: Discarding escalation notification email {message_detail.get('id')} from {message_detail.get('from')}. Marking as read."
                    )
                    # Marcar como leído para que no se procese nuevamente
                    try:
                        service.users().messages().modify(
                            userId="me",
                            id=message_detail.get("id"),
                            body={"removeLabelIds": ["UNREAD"]},
                        ).execute()
                        logger.info(f"RQ Worker: Successfully marked escalation email {message_detail.get('id')} as read.")
                    except Exception as mark_e:
                        logger.error(f"RQ Worker: Failed to mark escalation email {message_detail.get('id')} as read: {mark_e}")
                    continue  # Saltar al siguiente mensaje
                
                sender_name, sender_email = parseaddr(message_detail.get("from"))

                # Find the correct tenant based on the recipient (To:) of the message
                # Not just the channel that received the webhook notification
                recipient_email = message_detail.get("to", "").strip()
                
                # Find channel that matches the recipient email (To: header)
                correct_channel = None
                if recipient_email:
                    correct_channel = ChannelModel.objects.filter(
                        configuration__user_email=recipient_email, 
                        is_active=True
                    ).first()
                
                # If no specific channel found for recipient, use the webhook channel as fallback
                if correct_channel:
                    tenant_id = correct_channel.tenant_id
                    logger.info(f"RQ Worker: Found correct channel {correct_channel.id} for recipient {recipient_email}, tenant {tenant_id}")
                else:
                    tenant_id = channel_model.tenant_id
                    logger.info(f"RQ Worker: No specific channel for recipient {recipient_email}, using webhook channel tenant {tenant_id}")
                customer = customer_repo.find_by_contact_value_and_tenant(
                    tenant_id, sender_email
                )
                if customer:
                    logger.info(
                        f"RQ Worker: Found existing customer {customer.id} for {sender_email} belonging to tenant {tenant_id}"
                    )
                else:
                    logger.info(
                        f"RQ Worker: Sender {sender_email} is not a known customer for tenant {tenant_id}. Will create new customer."
                    )

                # Get all channel emails for the determined tenant
                tenant_channel_emails = set(
                    ChannelModel.objects.filter(
                        tenant_id=tenant_id, type="EMAIL"
                    ).values_list("configuration__user_email", flat=True)
                )

                # ANTI-LOOP PROTECTION: discard escalation-related subjects
                escalation_subject_keywords = [
                    "escalado", "escalación", "reenvio", "reenvío", "forwarded",
                    "su consulta ha sido", "notificación de escalamiento"
                ]
                
                message_subject = message_detail.get("subject", "").lower()
                is_escalation_subject = any(keyword in message_subject for keyword in escalation_subject_keywords)
                
                # Only check subject keywords, not sender blacklist (for testing)
                if is_escalation_subject:
                    logger.warning(
                        f"RQ Worker: ANTI-LOOP PROTECTION - Discarding escalation message from {sender_email} "
                        f"(subject: '{message_detail.get('subject')}'). Marking as read."
                    )
                    try:
                        service.users().messages().modify(
                            userId="me",
                            id=message_detail.get("id"),
                            body={"removeLabelIds": ["UNREAD"]},
                        ).execute()
                        logger.info(f"RQ Worker: Successfully marked escalation email {message_detail.get('id')} as read.")
                    except Exception as mark_e:
                        logger.error(f"RQ Worker: Failed to mark escalation email {message_detail.get('id')} as read: {mark_e}")
                    continue  # Skip processing this message

                # Check if the sender is the tenant itself or a system notification
                if (
                    sender_email in tenant_channel_emails
                    or sender_email in system_notification_emails
                ):
                    logger.info(
                        f"RQ Worker: Discarding message from {sender_email} (tenant internal or system notification). Marking as read."
                    )
                    # Mark the email as read using the Gmail API service
                    try:
                        service.users().messages().modify(
                            userId="me",
                            id=message_detail.get("id"),
                            body={"removeLabelIds": ["UNREAD"]},
                        ).execute()
                        logger.info(
                            f"RQ Worker: Successfully marked message {message_detail.get('id')} as read."
                        )
                    except HttpError as mark_e:
                        logger.error(
                            f"RQ Worker: Failed to mark message {message_detail.get('id')} as read (HTTP Error): {mark_e.content}"
                        )
                    except Exception as mark_e:
                        logger.error(
                            f"RQ Worker: Failed to mark message {message_detail.get('id')} as read: {mark_e}"
                        )
                    continue  # Skip processing this message

                logger.info(
                    f"RQ Worker: Identifying customer {sender_email} for tenant {tenant_id}"
                )
                identify_dto = IdentifyCustomerDTO(
                    tenant_id=tenant_id,
                    name=sender_name or sender_email,
                    contact_value=sender_email,
                )
                customer_dto = customer_service.identify_customer(identify_dto)
                customer_id = customer_dto.id

                channel_id = channel_model.id
                conversation_id = uuid.uuid4()

                event_content = f"Subject: {message_detail.get('subject')}\n\n{message_detail.get('body')}"
                # --- Usage Limit Check before publishing MessageAdded ---
                tenant_service = TenantApplicationService(DjangoTenantRepository())
                if not tenant_service.can_perform_interaction(tenant_id):
                    logger.warning(
                        f"RQ Worker: Tenant {tenant_id} has exceeded their usage limit. MessageAdded event not published."
                    )
                    # Log the error interaction
                    error_interaction_repo = DjangoErrorInteractionRepository()
                    from core.tenant_management.domain.entities import ErrorInteraction
                    error_interaction = ErrorInteraction(
                        id=uuid.uuid4(),
                        tenant_id=tenant_id,
                        error_type="UsageLimitExceeded",
                        details={
                            "message": f"Tenant {tenant_id} has exceeded their usage limit. Message from {sender_email} was not processed.",
                            "sender": sender_email,
                            "subject": message_detail.get("subject"),
                        },
                    )
                    error_interaction_repo.save(error_interaction)
                    # DO NOT mark the message as read. This allows for reprocessing later
                    # or manual intervention. We simply skip publishing the event.
                    continue  # Skip publishing event and move to next message
                # --- End Usage Limit Check ---

                event = MessageAdded(
                    message_id=uuid.uuid4(),
                    conversation_id=conversation_id,
                    customer_id=customer_id,
                    channel_id=channel_id,
                    tenant_id=tenant_id,
                    content=event_content,
                    sender="customer",
                    timestamp=timezone.now(),
                )

                logger.info(
                    f"RQ Worker: Publishing MessageAdded event for conversation {conversation_id}"
                )
                EventBus.publish(event)
                logger.info("RQ Worker: Event published successfully.")

        # CRITICAL: Update the last_history_id to the new one from the notification
        channel_model.last_history_id = history_id
        channel_model.save()
        logger.info(
            f"RQ Worker: Updated last_history_id for channel {channel_model.id} to {history_id}"
        )

    except Exception as e:
        logger.error(
            f"RQ Worker: An unexpected error occurred during process_gmail_notification_task: {e}",
            exc_info=True,
        )
        # Depending on the error, you might want to re-raise to let RQ handle the failure
        raise

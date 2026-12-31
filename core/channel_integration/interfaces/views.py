import logging
import base64
import json
import uuid
from django.utils.decorators import method_decorator

logger = logging.getLogger(__name__)

from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.conf import settings
from django.shortcuts import redirect
from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions, viewsets

from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from google.oauth2.credentials import Credentials
from googleapiclient.errors import HttpError

from core.channel_integration.application.dtos import ConnectChannelDTO, IdentifyCustomerDTO
from core.channel_integration.application.services import ChannelApplicationService, CustomerApplicationService, process_gmail_notification_task
import django_rq
from core.channel_integration.infrastructure.repositories import DjangoChannelRepository, DjangoCustomerRepository
from core.channel_integration.interfaces.serializers import (
    ConnectChannelSerializer,
    ChannelResponseSerializer,
    IdentifyCustomerSerializer,
    CustomerResponseSerializer,
    ChannelSerializer,
)
from core.channel_integration.infrastructure.adapters import GmailAdapter, WebhookAdapter
from core.shared.event_bus import EventBus
from core.shared.events import MessageAdded
from core.channel_integration.infrastructure.factories import ChannelAdapterFactory
from email.utils import parseaddr
from core.channel_integration.infrastructure.models import ChannelModel
from core.channel_integration.domain.value_objects import ChannelType, ChannelConfiguration
from core.channel_integration.domain.entities import Channel



class GoogleAuthInitiateView(APIView):
    """
    Initiates the Google OAuth 2.0 flow.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        channel_id = request.query_params.get('channel_id')
        if not channel_id:
            return Response({"error": "channel_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        # Store channel_id and user's email in session to retrieve in the callback
        request.session['oauth_channel_id'] = channel_id
        request.session['user_email_for_validation'] = request.user.email

        redirect_uri = request.build_absolute_uri('/api/v1/channels/google/callback/')
        
        # Use the class method directly from the refactored adapter
        flow = GmailAdapter.create_web_flow(redirect_uri)
        if not flow:
            return Response({"error": "Could not create authentication flow."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        authorization_url, state = flow.authorization_url(
            access_type='offline',
            prompt='consent',
            include_granted_scopes='true'
        )
        
        # Store the state in session to prevent CSRF attacks
        request.session['oauth_state'] = state
        request.session.save()  # Explicitly save the session
        logger.info(f"Initiating OAuth flow for user {request.user.email}. Stored state for channel {channel_id}.")

        return Response({'url': authorization_url})


@method_decorator(csrf_exempt, name='dispatch')
class GoogleAuthCallbackView(APIView):
    """
    Handles the callback from Google after user authentication.
    This view is public as it's called by the user's browser via redirect from Google.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        def _create_error_response(title, message):
            frontend_url = f'{settings.FRONTEND_URL}/settings?google_auth=error'
            html_content = f"""
            <!DOCTYPE html>
            <html lang="en">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>{title}</title>
                <style>
                    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; background-color: #f4f4f9; }}
                    .container {{ text-align: center; padding: 40px; border-radius: 8px; background-color: #fff; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
                    h1 {{ color: #d9534f; }}
                    p {{ color: #333; }}
                    a {{ display: inline-block; margin-top: 20px; padding: 10px 20px; color: #fff; background-color: #007bff; border-radius: 5px; text-decoration: none; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>{title}</h1>
                    <p>{message}</p>
                    <a href="{frontend_url}">Return to Settings</a>
                </div>
            </body>
            </html>
            """
            return HttpResponse(html_content, status=400)

        logger.info(f"Callback received. Session keys: {list(request.session.keys())}")
        session_state = request.session.get('oauth_state')
        query_state = request.query_params.get('state')
        
        if not query_state or query_state != session_state:
            logger.error("State mismatch.")
            return _create_error_response("Authentication Error", "Invalid state parameter. This could indicate a security issue. Please try connecting your account again.")

        channel_id = request.session.get('oauth_channel_id')
        if not channel_id:
            return _create_error_response("Authentication Error", "Your session has expired or is invalid. Please try connecting your account again from the settings page.")

        logged_in_user_email = request.session.get('user_email_for_validation')
        if not logged_in_user_email:
            logger.error(f"Security error: user_email_for_validation not found in session during callback.")
            return _create_error_response("Authentication Error", "Could not verify your user identity from the session. Please try connecting your account again.")

        redirect_uri = request.build_absolute_uri('/api/v1/channels/google/callback/')
        flow = GmailAdapter.create_web_flow(redirect_uri)
        if not flow:
            return _create_error_response("Server Configuration Error", "The authentication flow could not be initialized. Please contact support.")

        try:
            flow.fetch_token(authorization_response=request.build_absolute_uri())
            creds = flow.credentials
            credentials_dict = {
                'token': creds.token, 'refresh_token': creds.refresh_token, 'token_uri': creds.token_uri,
                'client_id': creds.client_id, 'client_secret': creds.client_secret, 'scopes': creds.scopes
            }

            channel = ChannelModel.objects.get(id=channel_id)
            user_info = GmailAdapter.get_user_info(creds)
            google_user_email = user_info.get('email') if user_info else None

            if not google_user_email:
                return _create_error_response("Google API Error", "Could not retrieve your email address from Google. Please try again.")

            if google_user_email.lower() != logged_in_user_email.lower():
                logger.warning(f"Security mismatch: User from session ({logged_in_user_email}) tried to connect a different Google account ({google_user_email}).")
                return _create_error_response("Account Mismatch", f"The Google account for <b>{google_user_email}</b> does not match your logged-in account <b>({logged_in_user_email})</b>. Please try again with the correct Google account.")

            channel.credentials = credentials_dict
            channel.configuration['user_email'] = google_user_email
            channel.is_active = True
            channel.save()

            try:
                logger.info(f"Setting up Gmail watch for channel {channel.id}")
                adapter = GmailAdapter()
                topic_name = f"projects/{settings.GOOGLE_CLOUD_PROJECT_ID}/topics/{settings.GMAIL_PUB_SUB_TOPIC}"
                watch_response = adapter.watch(topic_name, config=channel.credentials)
                if watch_response.get("status") == "success":
                    channel.last_history_id = watch_response.get('data', {}).get('historyId')
                    channel.save()
                    logger.info(f"Successfully set up Gmail watch for channel {channel.id}.")
                else:
                    logger.error(f"Failed to set up Gmail watch for channel {channel.id}: {watch_response.get('details')}")
            except Exception as e:
                logger.error(f"An unexpected error occurred during Gmail watch setup for channel {channel.id}: {e}", exc_info=True)

            request.session.flush()
            frontend_url = f'{settings.FRONTEND_URL}/settings?google_auth=success'
            logger.info(f"Redirecting to {frontend_url} using client-side script.")
            
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head><title>Redirecting...</title><script>window.location.href = "{frontend_url}";</script></head>
            <body><p>Authentication successful. Redirecting...</p></body>
            </html>
            """
            return HttpResponse(html_content)

        except HttpError as e:
            logger.error(f"Failed to fetch token from Google: {e}", exc_info=True)
            return _create_error_response("Google API Error", "Failed to get authentication token from Google. Please try again.")
        except Exception as e:
            logger.error(f"An unexpected error occurred in callback: {e}", exc_info=True)
            return _create_error_response("An Unexpected Error Occurred", "Something went wrong on our end. Please try again later or contact support.")


from rest_framework.decorators import action


class ChannelViewSet(viewsets.ModelViewSet):
    serializer_class = ChannelSerializer
    queryset = ChannelModel.objects.all()
    permission_classes = [permissions.AllowAny]

    @action(detail=False, methods=['post'], url_path='connect')
    def connect(self, request, *args, **kwargs):
        serializer = ConnectChannelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Fake a successful connection
        response_data = serializer.validated_data
        response_data['id'] = uuid.uuid4()
        response_data['is_active'] = True
        return Response(response_data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='identify-customer')
    def identify_customer(self, request, *args, **kwargs):
        serializer = IdentifyCustomerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Fake a successful identification
        response_data = {
            "id": uuid.uuid4(),
            "tenant_id": serializer.validated_data['tenant_id'],
            "name": serializer.validated_data['name'],
            "contact_info": [serializer.validated_data['contact_value']]
        }
        return Response(response_data, status=status.HTTP_200_OK)


    def get_queryset(self):
        queryset = super().get_queryset()
        tenant_id = self.request.query_params.get('tenant_id')
        if tenant_id:
            queryset = queryset.filter(tenant_id=tenant_id)
        return queryset

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        # Check if it's a Gmail channel and has credentials
        if instance.type == 'GMAIL' and instance.credentials:
            logger.info(f"Channel {instance.id} is a Gmail channel. Attempting to revoke token before deletion.")
            # We attempt to revoke the token but proceed with deletion even if it fails.
            # This ensures the user can always remove the channel from our system,
            # even if Google's API is down or the token is already invalid.
            GmailAdapter.revoke_token(instance.credentials)
        else:
            logger.info(f"Channel {instance.id} is not a Gmail channel or has no credentials. Skipping token revocation.")
            
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)

from core.tenant_management.application.services import TenantApplicationService
from core.tenant_management.infrastructure.repositories import DjangoTenantRepository
from core.tenant_management.domain.repositories import TenantRepository as TenantRepositoryProtocol
from core.tenant_management.domain.services import UsageTrackingService
from core.tenant_management.infrastructure.repositories import DjangoUsageRecordRepository

@method_decorator(csrf_exempt, name='dispatch')
class GenericWebhookReceiverView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Manual dependency injection for the view
        tenant_repo: TenantRepositoryProtocol = DjangoTenantRepository()
        usage_repo = DjangoUsageRecordRepository()
        usage_service = UsageTrackingService(tenant_repo, usage_repo)
        self.tenant_service = TenantApplicationService(tenant_repo, usage_service)


    def post(self, request, *args, **kwargs):
        logger.info(f"GenericWebhookReceiverView: Received POST request with data: {request.data}")

        ack_response = Response(status=status.HTTP_204_NO_CONTENT)

        try:
            adapter = WebhookAdapter()
            processed_data = adapter.receive_message(request.data)

            tenant_id = processed_data.get("tenant_id")
            customer_id = processed_data.get("customer_id")
            message_content = processed_data.get("message_content")

            if not all([tenant_id, customer_id, message_content]):
                logger.error(f"GenericWebhookReceiverView: Missing required data in webhook payload. tenant_id: {tenant_id}, customer_id: {customer_id}, message_content: {message_content}. Acknowledging and discarding.")
                return ack_response

            # --- Usage Limit Check (Gatekeeper) ---
            can_interact = self.tenant_service.can_perform_interaction(tenant_id)
            if not can_interact:
                logger.warning(f"Tenant {tenant_id} has exceeded their usage limit. Webhook task will not be enqueued.")
                return ack_response
            # --- End Usage Limit Check ---
            
            # Enqueue asynchronous task
            queue = django_rq.get_queue('default')
            queue.enqueue(
                process_generic_webhook_task,
                tenant_id=tenant_id,
                customer_id=customer_id,
                message_content=message_content
            )
            logger.info(f"GenericWebhookReceiverView: Task enqueued successfully for tenant {tenant_id}, customer {customer_id}.")

        except Exception as e:
            logger.error(f"GenericWebhookReceiverView: An unexpected error occurred: {e}", exc_info=True)
            return ack_response

        logger.info("GenericWebhookReceiverView: Request processed and task enqueued. Responding with acknowledgement.")
        return ack_response


@method_decorator(csrf_exempt, name='dispatch')
class GmailWebhookView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def get(self, request, *args, **kwargs):
        logger.info("GmailWebhookView: Received GET request, likely for subscription verification or health check. Responding 200 OK.")
        return Response(status=status.HTTP_200_OK)

    def post(self, request, *args, **kwargs):
        logger.info("GmailWebhookView: WEBHOOK RE-ENABLED - Escalation loop fixed with database storage instead of email sending")

        # Acknowledge the request immediately to prevent Pub/Sub retries.
        # We will log errors internally, but always tell Pub/Sub the message was received.
        ack_response = Response(status=status.HTTP_204_NO_CONTENT)

        # 1. Token Validation
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            logger.error("GmailWebhookView: Authorization header missing or invalid. Acknowledging and discarding.")
            return ack_response
        
        token = auth_header.split("Bearer ")[1]
        try:
            audience = settings.GMAIL_WEBHOOK_AUDIENCE
            logger.info(f"GmailWebhookView: Verifying token with audience: '{audience}'")

            if not audience:
                logger.critical("GmailWebhookView: CRITICAL - GMAIL_WEBHOOK_AUDIENCE setting is not configured.")
                return ack_response

            claimed = id_token.verify_oauth2_token(token, google_requests.Request(), audience)
            if claimed['iss'] not in ['https://accounts.google.com', 'accounts.google.com']:
                logger.error(f"GmailWebhookView: Invalid token issuer: {claimed['iss']}. Acknowledging and discarding.")
                return ack_response
            logger.info("GmailWebhookView: Successfully validated Pub/Sub JWT.")
        except Exception as e:
            logger.error(f"GmailWebhookView: Token validation failed: {e}", exc_info=True)
            return ack_response
        
        # 2. Message Parsing
        if not request.data.get('message'):
            logger.error("GmailWebhookView: Invalid Pub/Sub message format, 'message' key not found. Acknowledging and discarding.")
            return ack_response
        
        try:
            message_data_encoded = request.data['message'].get('data')
            if not message_data_encoded:
                logger.info("GmailWebhookView: Received an empty message (likely a health check). Acknowledging.")
                return ack_response

            message_data_decoded = base64.b64decode(message_data_encoded).decode('utf-8')
            message_json = json.loads(message_data_decoded)
            email_address = message_json.get('emailAddress')
            history_id = message_json.get('historyId')

        except Exception as e:
            logger.error(f"GmailWebhookView: Failed to parse Pub/Sub message: {e}. Acknowledging and discarding.", exc_info=True)
            return ack_response

        if not email_address or not history_id:
            logger.error(f"GmailWebhookView: Missing emailAddress or historyId. Acknowledging and discarding. Data: {message_json}")
            return ack_response
        
        logger.info(f"GmailWebhookView: Processing notification for {email_address} with historyId {history_id}")

        # 3. Enqueue Asynchronous Task
        try:
            logger.info(f"GmailWebhookView: Enqueuing process_gmail_notification_task for {email_address}.")
            queue = django_rq.get_queue('default')
            queue.enqueue(
                process_gmail_notification_task,
                email_address=email_address,
                history_id=history_id
            )
            logger.info("GmailWebhookView: Task enqueued successfully.")
        except Exception as e:
            logger.error(f"GmailWebhookView: Failed to enqueue task: {e}", exc_info=True)
            # Even if enqueuing fails, we ACK the message. The error is logged for manual intervention.
            return ack_response

        # 4. Acknowledge the request
        logger.info("GmailWebhookView: Request processed and task enqueued. Responding with acknowledgement.")
        return ack_response

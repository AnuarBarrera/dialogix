import uuid
import logging
from django.shortcuts import redirect
from django.urls import reverse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from google_auth_oauthlib.flow import Flow

from core.channel_integration.domain.value_objects import ChannelConfiguration
from core.channel_integration.infrastructure.adapters import GmailAdapter
from core.channel_integration.infrastructure.repositories import DjangoChannelRepository

logger = logging.getLogger(__name__)

class GmailAuthURLView(APIView):
    """
    Generates the Google OAuth 2.0 authorization URL.
    """
    def get(self, request, *args, **kwargs):
        channel_id = request.query_params.get('channel_id')
        if not channel_id:
            return Response({"error": "channel_id query parameter is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            uuid.UUID(channel_id)
        except ValueError:
            return Response({"error": "Invalid channel_id format."}, status=status.HTTP_400_BAD_REQUEST)

        adapter = GmailAdapter()
        
        # The redirect URI must be absolute and match what's in Google Cloud Console.
        redirect_uri = request.build_absolute_uri(reverse('gmail-oauth-callback'))
        
        flow = adapter._create_web_flow(redirect_uri)
        if not flow:
            return Response({"error": "Could not create Gmail authentication flow. Check server logs."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # Use state to pass the channel_id and for CSRF protection.
        state = f"channel_id={channel_id}"
        
        authorization_url, generated_state = flow.authorization_url(
            access_type='offline', 
            prompt='consent',
            state=state
        )
        
        # Store the state in the session for later verification
        request.session['oauth_state'] = generated_state
        request.session['channel_id_for_oauth'] = channel_id # Also save channel_id directly

        logger.info(f"Generated Gmail auth URL for channel {channel_id}: {authorization_url}")
        
        return Response({"url": authorization_url}, status=status.HTTP_200_OK)


class GmailOAuth2CallbackView(APIView):
    """
    Handles the callback from Google after user authorization.
    """
    def get(self, request, *args, **kwargs):
        state = request.query_params.get('state')
        code = request.query_params.get('code')
        
        session_state = request.session.get('oauth_state')
        channel_id = request.session.get('channel_id_for_oauth')

        if not all([state, code, session_state, channel_id]):
            logger.warning("OAuth callback missing state, code, or session data.")
            return redirect('http://localhost:3000/dashboard/settings?gmail_status=error&reason=missing_data')

        if state != session_state:
            logger.error(f"OAuth state mismatch. Expected '{session_state}', got '{state}'.")
            return redirect('http://localhost:3000/dashboard/settings?gmail_status=error&reason=state_mismatch')

        try:
            adapter = GmailAdapter()
            redirect_uri = request.build_absolute_uri(reverse('gmail-oauth-callback'))
            
            flow = adapter._create_web_flow(redirect_uri)
            if not flow:
                 raise Exception("Could not create Gmail authentication flow.")

            # Exchange the authorization code for credentials
            flow.fetch_token(code=code)
            credentials = flow.credentials

            # Save the credentials to the channel configuration
            repo = DjangoChannelRepository()
            channel = repo.find_by_id(uuid.UUID(channel_id))
            
            if not channel:
                raise Exception(f"Channel with ID {channel_id} not found.")

            # Create a new configuration object instead of modifying the frozen one
            new_config = ChannelConfiguration(
                api_key=channel.configuration.api_key,
                api_secret=channel.configuration.api_secret,
                credentials={
                    'token': credentials.token,
                    'refresh_token': credentials.refresh_token,
                    'token_uri': credentials.token_uri,
                    'client_id': credentials.client_id,
                    'client_secret': credentials.client_secret,
                    'scopes': credentials.scopes
                }
            )
            
            channel.configuration = new_config
            channel.is_active = True
            
            repo.save(channel)
            
            logger.info(f"Successfully saved Gmail credentials for channel {channel_id}.")
            
            # Clean up session
            del request.session['oauth_state']
            del request.session['channel_id_for_oauth']

            return redirect('http://localhost:3000/dashboard/settings?gmail_status=success')

        except Exception as e:
            logger.error(f"Error in Gmail OAuth callback for channel {channel_id}: {e}", exc_info=True)
            return redirect(f'http://localhost:3000/dashboard/settings?gmail_status=error&reason=processing_failed')
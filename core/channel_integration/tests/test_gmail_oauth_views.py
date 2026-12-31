
import uuid
from unittest.mock import patch, MagicMock
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

from core.tenant_management.models import TenantModel, Plan, Subscription
from core.channel_integration.infrastructure.models import ChannelModel
from core.channel_integration.domain.value_objects import ChannelType
from django.contrib.auth import get_user_model

User = get_user_model()

class GmailOAuthViewsTests(APITestCase):

    def setUp(self):
        self.plan = Plan.objects.create(name="default", max_daily_interactions=100, max_monthly_interactions=1000)
        self.tenant = TenantModel.objects.create(name="Test Tenant", status="active")
        self.subscription = Subscription.objects.create(tenant=self.tenant, plan=self.plan, status="active")
        
        user = User.objects.create_user(
            username='test@example.com',
            email='test@example.com', 
            password='password'
        )
        user.tenant = self.tenant
        user.save()
        self.user = user
        self.client.force_authenticate(user=self.user)

        self.channel = ChannelModel.objects.create(
            id=uuid.uuid4(),
            tenant_id=self.tenant.id,
            type=ChannelType.EMAIL.value,
            configuration={},
            is_active=False
        )
        self.auth_url = reverse('google-auth-initiate')
        self.callback_url = reverse('google-auth-callback')

    @patch('core.channel_integration.infrastructure.adapters.GmailAdapter.create_web_flow')
    def test_get_auth_url_success(self, mock_create_web_flow):
        """
        Ensure the auth URL view returns a valid URL and sets session state.
        """
        # Mock the flow object and its authorization_url method
        mock_flow = MagicMock()
        mock_flow.authorization_url.return_value = ("https://mock.auth.url/123", "mock_state_123")
        
        mock_create_web_flow.return_value = mock_flow

        response = self.client.get(self.auth_url, {'channel_id': str(self.channel.id)}, HTTP_X_FORWARDED_PROTO='https', secure=True)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['url'], "https://mock.auth.url/123")
        
        # Check that state and channel_id are in the session
        self.assertEqual(self.client.session['oauth_state'], "mock_state_123")
        self.assertEqual(self.client.session['oauth_channel_id'], str(self.channel.id))
        mock_create_web_flow.assert_called_once()

    def test_get_auth_url_missing_channel_id(self):
        """
        Ensure the view returns a 400 if channel_id is missing.
        """
        response = self.client.get(self.auth_url, HTTP_X_FORWARDED_PROTO='https', secure=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("channel_id is required", response.data['error'])

    @patch('core.channel_integration.infrastructure.adapters.GmailAdapter.get_user_info')
    @patch('core.channel_integration.infrastructure.adapters.GmailAdapter.create_web_flow')
    def test_oauth_callback_success(self, mock_create_web_flow, mock_get_user_info):
        """
        Ensure the OAuth callback view handles a successful authorization,
        updates the channel, and returns the redirect script.
        """
        # --- Setup ---
        session = self.client.session
        session['oauth_state'] = 'mock_state_from_google'
        session['oauth_channel_id'] = str(self.channel.id)
        session['user_email_for_validation'] = self.user.email
        session.save()

        # Mock the credentials object with serializable data
        mock_credentials = MagicMock()
        mock_credentials.token = 'mock_token'
        mock_credentials.refresh_token = 'mock_refresh_token'
        mock_credentials.token_uri = 'https://oauth2.googleapis.com/token'
        mock_credentials.client_id = 'mock_client_id'
        mock_credentials.client_secret = 'mock_client_secret'
        mock_credentials.scopes = ['https://www.googleapis.com/auth/gmail.send']

        mock_flow = MagicMock()
        mock_flow.credentials = mock_credentials
        # The view calls fetch_token, which we can mock here
        mock_flow.fetch_token.return_value = None 
        
        mock_create_web_flow.return_value = mock_flow
        mock_get_user_info.return_value = {'email': 'test@example.com'}

        # Mock the watch response to avoid external calls
        with patch('core.channel_integration.infrastructure.adapters.GmailAdapter.watch') as mock_watch:
            mock_watch.return_value = {'status': 'success', 'data': {'historyId': '12345', 'expiration': '999999'}}
            
            # --- Action ---
            callback_query_params = "?state=mock_state_from_google&code=mock_auth_code"
            response = self.client.get(self.callback_url + callback_query_params, HTTP_X_FORWARDED_PROTO='https', secure=True)

        # --- Assertions ---
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(b'window.location.href', response.content)

        # Verify the channel was updated and saved
        updated_channel = ChannelModel.objects.get(id=self.channel.id)
        self.assertTrue(updated_channel.is_active)
        self.assertEqual(updated_channel.credentials['token'], 'mock_token')
        self.assertEqual(updated_channel.configuration['user_email'], 'test@example.com')
        self.assertEqual(updated_channel.last_history_id, '12345')

        # Verify session is flushed
        self.assertNotIn('oauth_state', self.client.session)
        self.assertNotIn('oauth_channel_id', self.client.session)

    def test_oauth_callback_state_mismatch(self):
        """
        Ensure the callback view fails if the state does not match.
        """
        session = self.client.session
        session['oauth_state'] = 'a_different_state_in_session'
        session['oauth_channel_id'] = str(self.channel.id)
        session.save()

        callback_query_params = "?state=state_from_google&code=mock_auth_code"
        response = self.client.get(self.callback_url + callback_query_params, HTTP_X_FORWARDED_PROTO='https', secure=True)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(b"Invalid state parameter", response.content)

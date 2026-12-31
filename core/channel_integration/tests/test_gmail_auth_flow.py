import uuid
from unittest.mock import patch, MagicMock
from django.urls import reverse
from django.test import override_settings
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from core.tenant_management.domain.entities import Tenant
from core.tenant_management.models import Plan, Subscription, TenantModel
from core.channel_integration.infrastructure.models import ChannelModel
from django.contrib.auth import get_user_model

User = get_user_model()

@override_settings(
    FRONTEND_URL='http://localhost:3000',
    GOOGLE_CLOUD_PROJECT_ID='test-project',
    GMAIL_PUB_SUB_TOPIC='test-topic'
)
class GmailAuthFlowTests(APITestCase):

    def setUp(self):
        self.tenant = TenantModel.objects.create(name='Test Tenant', status='active')
        self.plan, _ = Plan.objects.get_or_create(
            name='Free',
            defaults={
                "max_daily_interactions": 10,
                "max_monthly_interactions": 100
            }
        )
        self.subscription = Subscription.objects.create(tenant=self.tenant, plan=self.plan, status='active')
        user = User.objects.create_user(
            username='testuser@example.com', 
            email='testuser@example.com', 
            password='password'
        )
        user.tenant = self.tenant
        user.save()
        self.user = user
        
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        
        self.channel = ChannelModel.objects.create(
            tenant_id=self.tenant.id,
            type='GMAIL',
            is_active=False,
            configuration={}
        )

    def _prepare_session_for_callback(self, state='test_state'):
        session = self.client.session
        session['oauth_channel_id'] = str(self.channel.id)
        session['oauth_state'] = state
        session['user_email_for_validation'] = self.user.email
        session.save()

    @patch('core.channel_integration.infrastructure.adapters.GmailAdapter.create_web_flow')
    @patch('core.channel_integration.infrastructure.adapters.GmailAdapter.get_user_info')
    def test_google_auth_callback_email_mismatch(self, mock_get_user_info, mock_create_web_flow):
        """
        Test that the callback view returns a 400 error if the Google email
        does not match the logged-in user's email.
        """
        # Arrange
        self._prepare_session_for_callback()
        
        # Mock the Google Flow and credentials
        mock_flow = MagicMock()
        mock_creds = MagicMock()
        mock_flow.fetch_token.return_value = None
        mock_flow.credentials = mock_creds
        mock_create_web_flow.return_value = mock_flow
        
        # Mock the user info from Google to return a DIFFERENT email
        mock_get_user_info.return_value = {'email': 'different.user@gmail.com'}

        # Act
        url = reverse('google-auth-callback') + '?state=test_state'
        response = self.client.get(url, HTTP_X_FORWARDED_PROTO='https', secure=True)

        # Assert
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # Check for key phrases in the HTML response content
        self.assertIn(b'Account Mismatch', response.content)
        self.assertIn(b'does not match your logged-in account', response.content)
        self.assertIn(b'different.user@gmail.com', response.content)
        
        # Verify channel was not updated
        self.channel.refresh_from_db()
        self.assertFalse(self.channel.is_active)
        self.assertIsNone(self.channel.credentials)

    @patch('core.channel_integration.infrastructure.adapters.GmailAdapter.watch')
    @patch('core.channel_integration.infrastructure.adapters.GmailAdapter.create_web_flow')
    @patch('core.channel_integration.infrastructure.adapters.GmailAdapter.get_user_info')
    def test_google_auth_callback_email_match_success(self, mock_get_user_info, mock_create_web_flow, mock_watch):
        """
        Test the successful callback flow where the Google email matches the logged-in user's email.
        """
        # Arrange
        self._prepare_session_for_callback()
        
        mock_flow = MagicMock()
        mock_creds = MagicMock()
        mock_creds.token = 'test_token'
        mock_creds.refresh_token = 'test_refresh_token'
        mock_creds.token_uri = 'http://token.uri'
        mock_creds.client_id = 'test_client_id'
        mock_creds.client_secret = 'test_client_secret'
        mock_creds.scopes = ['email', 'profile']
        
        mock_flow.fetch_token.return_value = None
        mock_flow.credentials = mock_creds
        mock_create_web_flow.return_value = mock_flow
        
        # Mock user info to return the SAME email
        mock_get_user_info.return_value = {'email': self.user.email}
        
        # Mock the watch response
        mock_watch.return_value = {'status': 'success', 'data': {'historyId': '12345', 'expiration': '999999'}}

        # Act
        url = reverse('google-auth-callback') + '?state=test_state'
        response = self.client.get(url, HTTP_X_FORWARDED_PROTO='https', secure=True)

        # Assert
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(b'Redirecting...', response.content)
        
        # Verify channel was updated correctly
        self.channel.refresh_from_db()
        self.assertTrue(self.channel.is_active)
        self.assertIsNotNone(self.channel.credentials)
        self.assertEqual(self.channel.credentials['token'], 'test_token')
        self.assertEqual(self.channel.configuration['user_email'], self.user.email)
        self.assertEqual(self.channel.last_history_id, '12345')

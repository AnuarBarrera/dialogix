import uuid
import pytest
from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse

@pytest.mark.django_db
class ChannelIntegrationAPITests(APITestCase):
    def test_connect_channel_api(self):
        url = reverse('channel-connect')
        data = {
            "tenant_id": str(uuid.uuid4()),
            "channel_type": "email",
            "api_key": "test_api_key",
            "api_secret": "test_api_secret"
        }
        response = self.client.post(url, data, format='json', 
                                   HTTP_X_FORWARDED_PROTO='https', secure=True)
        assert response.status_code == status.HTTP_201_CREATED, response.data
        assert response.data['is_active'] is True

    def test_identify_customer_api(self):
        url = reverse('channel-identify-customer')
        data = {
            "tenant_id": str(uuid.uuid4()),
            "name": "API Customer",
            "contact_value": "api@example.com"
        }
        response = self.client.post(url, data, format='json', 
                                   HTTP_X_FORWARDED_PROTO='https', secure=True)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == "API Customer"
        assert "api@example.com" in response.data['contact_info']

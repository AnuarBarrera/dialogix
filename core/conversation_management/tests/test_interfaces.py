
import json
import uuid
import pytest
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

from core.channel_integration.infrastructure.models import CustomerModel

# Usaremos una base de datos de prueba en memoria para estas pruebas
@pytest.mark.django_db
class ConversationAPITests(APITestCase):

    def setUp(self):
        """
        Crea los datos necesarios para las pruebas de API.
        """
        self.tenant_id = uuid.uuid4()
        self.channel_id = uuid.uuid4()

        # Creamos los clientes que las pruebas esperan encontrar
        # La búsqueda se hace por contact_info__email=user_id
        CustomerModel.objects.create(
            id=uuid.uuid4(),
            tenant_id=self.tenant_id,
            name="API User",
            contact_info={"email": "api_user"}
        )
        CustomerModel.objects.create(
            id=uuid.uuid4(),
            tenant_id=self.tenant_id,
            name="Message User",
            contact_info={"email": "msg_user"}
        )
        CustomerModel.objects.create(
            id=uuid.uuid4(),
            tenant_id=self.tenant_id,
            name="Detail User",
            contact_info={"email": "detail_user_api"}
        )

    def test_start_conversation_api(self):
        url = reverse('conversation-start')
        data = {
            "tenant_id": str(self.tenant_id),
            "user_id": "api_user",
            "channel_id": str(self.channel_id),
            "initial_message": "Hello API"
        }
        response = self.client.post(url, data, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['user_id'] == "api_user"
        assert len(response.data['messages']) == 1

    def test_add_message_api(self):
        # Primero, creamos una conversación
        start_url = reverse('conversation-start')
        start_data = {
            "tenant_id": str(self.tenant_id),
            "user_id": "msg_user",
            "channel_id": str(self.channel_id),
            "initial_message": "First"
        }
        start_response = self.client.post(start_url, start_data, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        assert start_response.status_code == status.HTTP_201_CREATED, start_response.data
        conversation_id = start_response.data['id']

        # Luego, añadimos un mensaje
        add_url = reverse('message-add', kwargs={'conversation_id': conversation_id})
        add_data = {"content": "Second message", "sender": "USER"}
        add_response = self.client.post(add_url, add_data, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)

        assert add_response.status_code == status.HTTP_200_OK
        assert len(add_response.data['messages']) == 2
        assert add_response.data['messages'][1]['content'] == "Second message"

    def test_get_conversation_detail_api(self):
        # Creamos una conversación
        start_url = reverse('conversation-start')
        start_data = {
            "tenant_id": str(self.tenant_id),
            "user_id": "detail_user_api",
            "channel_id": str(self.channel_id),
            "initial_message": "Details"
        }
        start_response = self.client.post(start_url, start_data, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        assert start_response.status_code == status.HTTP_201_CREATED, start_response.data
        conversation_id = start_response.data['id']

        # Obtenemos los detalles
        detail_url = reverse('conversation-detail', kwargs={'conversation_id': conversation_id})
        detail_response = self.client.get(detail_url, HTTP_X_FORWARDED_PROTO='https', secure=True)

        assert detail_response.status_code == status.HTTP_200_OK
        assert detail_response.data['id'] == conversation_id

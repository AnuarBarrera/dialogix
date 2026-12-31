import uuid
import json
import pytest
from rest_framework.test import APITestCase
from django.urls import reverse
from rest_framework import status
from core.tenant_management.models import User, TenantModel

@pytest.mark.django_db
class RoutingRuleAPITests(APITestCase):

    def setUp(self):
        self.tenant = TenantModel.objects.create(name="Test Tenant")
        self.user = User.objects.create_user(username='testuser', email='testuser@example.com', password='testpassword', tenant_id=self.tenant.id)
        self.client.force_authenticate(user=self.user)

        self.rule_data = {
            'tenant_id': str(self.tenant.id),
            'priority': 10,
            'active': True,
            'rule_type': 'message_text',
            'conditions': [{'field': 'message_text', 'operator': 'contains', 'value': 'urgent'}],
            'action_type': 'escalate_to_agent',
            'forward_email': 'test@example.com'
        }

    def test_create_routing_rule(self):
        url = reverse('routing_escalation:escalation-rules-list')
        response = self.client.post(url, self.rule_data, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['tenant_id'] == str(self.tenant.id)
        assert response.data['priority'] == 10
        assert response.data['active'] is True

    def test_list_routing_rules(self):
        # Create a rule first
        self.client.post(reverse('routing_escalation:escalation-rules-list'), self.rule_data, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        
        url = reverse('routing_escalation:escalation-rules-list')
        # No need to pass tenant_id as query param, it comes from authenticated user
        response = self.client.get(url, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]['priority'] == 10

    def test_retrieve_routing_rule(self):
        # Create a rule
        create_response = self.client.post(reverse('routing_escalation:escalation-rules-list'), self.rule_data, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        rule_id = create_response.data['id']
        
        # Retrieve it
        url = reverse('routing_escalation:escalation-rules-detail', kwargs={'pk': rule_id})
        response = self.client.get(url, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == rule_id

    def test_update_routing_rule(self):
        # Create a rule
        create_response = self.client.post(reverse('routing_escalation:escalation-rules-list'), self.rule_data, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        rule_id = create_response.data['id']
        
        # Update it
        update_data = self.rule_data.copy()
        update_data['priority'] = 20
        update_data['active'] = False
        
        url = reverse('routing_escalation:escalation-rules-detail', kwargs={'pk': rule_id})
        response = self.client.put(url, update_data, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['priority'] == 20
        assert response.data['active'] is False

    def test_delete_routing_rule(self):
        # Create a rule
        create_response = self.client.post(reverse('routing_escalation:escalation-rules-list'), self.rule_data, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        rule_id = create_response.data['id']
        
        # Delete it
        url = reverse('routing_escalation:escalation-rules-detail', kwargs={'pk': rule_id})
        response = self.client.delete(url, HTTP_X_FORWARDED_PROTO='https', secure=True)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        
        # Verify it's gone
        get_response = self.client.get(url, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        assert get_response.status_code == status.HTTP_404_NOT_FOUND

@pytest.mark.django_db
class EscalationCaseAPITests(APITestCase):

    def setUp(self):
        self.tenant = TenantModel.objects.create(name="Test Tenant")
        self.user = User.objects.create_user(
            username='testuser', 
            email='testuser@example.com', 
            password='testpassword', 
            tenant_id=self.tenant.id
        )
        self.client.force_authenticate(user=self.user)

    def test_create_escalation_case_api(self):
        url = reverse('routing_escalation:escalation-cases-list')
        conversation_id = uuid.uuid4()
        data = {
            'conversation_id': str(conversation_id),
            'reason': 'customer_request',
            'status': 'new'
        }
        response = self.client.post(url, data, format='json', HTTP_X_FORWARDED_PROTO='https', secure=True)
        
        # Add debug information
        if response.status_code != 201:
            print(f"Response status: {response.status_code}")
            print(f"Response data: {response.json()}")
        
        assert response.status_code == 201
        response_data = response.json()
        # The tenant_id should be automatically set by the TenantQuerySetMixin
        assert response_data['tenant_id'] == str(self.tenant.id)
        assert response_data['conversation_id'] == str(conversation_id)
        assert response_data['reason'] == 'customer_request'
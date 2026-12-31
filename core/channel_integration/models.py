from django.db import models

class Channel(models.Model):
    channel_id = models.CharField(max_length=255, unique=True, primary_key=True)
    channel_type = models.CharField(max_length=50)  # e.g., 'whatsapp', 'email', 'telegram'
    configuration = models.JSONField(default=dict)
    status = models.CharField(max_length=50, default='disconnected')
    rate_limits = models.JSONField(default=dict)
    tenant_id = models.CharField(max_length=255) # Para multi-tenancy

    class Meta:
        db_table = 'channel_integration_channel'

class Customer(models.Model):
    customer_id = models.CharField(max_length=255, unique=True, primary_key=True)
    contact_info = models.JSONField(default=dict) # e.g., {'email': 'a@b.com', 'phone': '+123...'}
    preferred_channel = models.CharField(max_length=50, null=True, blank=True)
    conversation_history = models.JSONField(default=list) # Referencias a conversation_ids
    tenant_id = models.CharField(max_length=255) # Para multi-tenancy

    class Meta:
        db_table = 'channel_integration_customer'
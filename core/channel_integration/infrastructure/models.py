import uuid
from django.db import models

class ChannelModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.UUIDField()
    type = models.CharField(max_length=50)
    configuration = models.JSONField()
    credentials = models.JSONField(null=True, blank=True)
    last_history_id = models.CharField(max_length=255, null=True, blank=True)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "channel"
        verbose_name = "Channel"
        verbose_name_plural = "Channels"

class CustomerModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.UUIDField()
    name = models.CharField(max_length=255, null=True, blank=True)
    contact_info = models.JSONField() # Storing list of contact values

    class Meta:
        db_table = "customer"
        verbose_name = "Customer"
        verbose_name_plural = "Customers"

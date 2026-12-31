import uuid
from django.db import models


class AIModelModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.UUIDField()
    provider = models.CharField(max_length=50)
    model_name = models.CharField(max_length=255)
    temperature = models.FloatField(default=0.7)
    max_tokens = models.IntegerField(default=1024)
    is_active = models.BooleanField(default=True)
    cost_per_request = models.DecimalField(max_digits=10, decimal_places=5)

    class Meta:
        db_table = "ai_models"
        verbose_name = "AI Model"
        verbose_name_plural = "AI Models"
        indexes = [models.Index(fields=["tenant_id"])]

from django.db import models

class AIModel(models.Model):
    model_id = models.CharField(max_length=255, unique=True, primary_key=True)
    provider = models.CharField(max_length=255)
    configuration = models.JSONField(default=dict)
    capabilities = models.JSONField(default=list)
    cost_per_request = models.DecimalField(max_digits=10, decimal_places=5)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'ai_processing_aimodel'

class ProcessingResult(models.Model):
    result_id = models.CharField(max_length=255, unique=True, primary_key=True)
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE, related_name='processing_results')
    input_message = models.TextField()
    analysis = models.JSONField(default=dict)
    generated_response = models.TextField(blank=True, null=True)
    confidence = models.FloatField()
    processing_time = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ai_processing_processingresult'
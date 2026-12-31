import uuid
from django.db import models

class RoutingRuleModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.UUIDField()
    priority = models.IntegerField()
    active = models.BooleanField(default=True)
    conditions = models.JSONField()
    actions = models.JSONField()

    class Meta:
        db_table = 'routing_rule'

class EscalationCaseModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.UUIDField()
    conversation_id = models.UUIDField()
    reason = models.CharField(max_length=50)
    status = models.CharField(max_length=50)
    assigned_agent_id = models.UUIDField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'escalation_case'

# Nuevo modelo para las reglas de escalación
class EscalationRuleModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.UUIDField()
    rule_type = models.CharField(max_length=50)  # 'domain', 'user', 'message_reason'
    message_reason = models.CharField(max_length=100, null=True, blank=True)  # Valor específico para razón del mensaje
    conditions = models.JSONField()  # Condiciones específicas de la regla
    action_type = models.CharField(max_length=50)  # 'mark_as_read', 'forward', 'reply_only', 'reply_and_forward'
    forward_email = models.EmailField(null=True, blank=True)  # Email para reenvío/escalación
    reply_template = models.TextField(null=True, blank=True)  # Plantilla de respuesta
    priority = models.IntegerField()  # Add priority field
    active = models.BooleanField(default=True)  # Add active field
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'escalation_rule'

# Nuevo modelo para el registro de auditoría de escalaciones
class EscalationLogModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.UUIDField()
    message_id = models.UUIDField()
    rule_applied = models.ForeignKey(EscalationRuleModel, on_delete=models.CASCADE)
    action_taken = models.CharField(max_length=50)
    timestamp = models.DateTimeField(auto_now_add=True)
    details = models.JSONField()  # Detalles adicionales del proceso de escalación

    class Meta:
        db_table = 'escalation_log'

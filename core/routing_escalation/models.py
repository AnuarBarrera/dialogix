from django.db import models

class RoutingRule(models.Model):
    rule_id = models.CharField(max_length=255, unique=True, primary_key=True)
    conditions = models.JSONField(default=dict)
    actions = models.JSONField(default=dict)
    priority = models.IntegerField()
    active = models.BooleanField(default=True)
    tenant_id = models.CharField(max_length=255) # Para multi-tenancy

    class Meta:
        db_table = 'routing_escalation_routingrule'

class EscalationCase(models.Model):
    case_id = models.CharField(max_length=255, unique=True, primary_key=True)
    conversation_id = models.CharField(max_length=255)
    reason = models.TextField()
    assigned_agent = models.CharField(max_length=255, null=True, blank=True)
    status = models.CharField(max_length=50, default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    tenant_id = models.CharField(max_length=255) # Para multi-tenancy

    class Meta:
        db_table = 'routing_escalation_escalationcase'
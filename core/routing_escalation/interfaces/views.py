from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
import uuid

from core.routing_escalation.infrastructure.models import EscalationRuleModel, EscalationLogModel, EscalationCaseModel
from core.routing_escalation.interfaces.serializers import EscalationRuleSerializer, EscalationLogSerializer, EscalationCaseSerializer
from core.shared.middleware.tenant_isolation import TenantQuerySetMixin, enforce_tenant_isolation

class EscalationRuleViewSet(TenantQuerySetMixin, viewsets.ModelViewSet):
    queryset = EscalationRuleModel.objects.all()
    serializer_class = EscalationRuleSerializer
    permission_classes = [IsAuthenticated]
    
    @enforce_tenant_isolation
    @action(detail=False, methods=['get'], url_path='by-tenant/(?P<tenant_id>[^/.]+)')
    def by_tenant(self, request, tenant_id=None):
        """Obtener reglas de escalación por tenant_id - DEPRECATED: Use default list endpoint"""
        # This endpoint is now redundant due to automatic tenant filtering
        # but keeping for backward compatibility
        rules = self.get_queryset()
        serializer = self.get_serializer(rules, many=True)
        return Response(serializer.data)

class EscalationLogViewSet(TenantQuerySetMixin, viewsets.ReadOnlyModelViewSet):
    queryset = EscalationLogModel.objects.all()
    serializer_class = EscalationLogSerializer
    permission_classes = [IsAuthenticated]

    @enforce_tenant_isolation
    @action(detail=False, methods=['get'], url_path='by-tenant/(?P<tenant_id>[^/.]+)')
    def by_tenant(self, request, tenant_id=None):
        """Obtener registros de escalación por tenant_id - DEPRECATED: Use default list endpoint"""
        # This endpoint is now redundant due to automatic tenant filtering
        logs = self.get_queryset()
        serializer = self.get_serializer(logs, many=True)
        return Response(serializer.data)

class EscalationCaseViewSet(TenantQuerySetMixin, viewsets.ModelViewSet):
    queryset = EscalationCaseModel.objects.all()
    serializer_class = EscalationCaseSerializer
    permission_classes = [IsAuthenticated]
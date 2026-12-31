from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core.routing_escalation.interfaces.views import EscalationRuleViewSet, EscalationLogViewSet, EscalationCaseViewSet

# Crear un router y registrar los viewsets
router = DefaultRouter()
router.register(r'escalation-rules', EscalationRuleViewSet, basename='escalation-rules')
router.register(r'escalation-logs', EscalationLogViewSet, basename='escalation-logs')
router.register(r'escalation-cases', EscalationCaseViewSet, basename='escalation-cases')

# Definir las URLs
urlpatterns = [
    path('', include(router.urls)),
]
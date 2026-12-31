import pytest
import uuid
from unittest.mock import patch, MagicMock
from django.test import TestCase
from django.core.cache import cache

from core.shared.events import GeminiApiRateLimitExceeded
from core.tenant_management.application.services import handle_gemini_api_rate_limit_exceeded
from core.ai_processing.application.services import AIProcessingApplicationService
from core.tenant_management.models import TenantModel, Plan, Subscription, TenantConfigurationModel, User
from core.tenant_management.domain.entities import PlanName

@pytest.mark.django_db
class TestCircuitBreakerHandler(TestCase):

    def setUp(self):
        self.tenant = TenantModel.objects.create(name="Circuit Breaker Tenant", status="active")
        TenantConfigurationModel.objects.create(tenant=self.tenant)
        User.objects.create(tenant=self.tenant, email="test@example.com", is_staff=True)
        self.cache_key = f"tenant:{self.tenant.id}:gemini_rate_limited"
        cache.delete(self.cache_key)

    @patch('core.tenant_management.application.services.notification_service.send_notification')
    def test_handler_opens_circuit_on_first_event(self, mock_send_notification):
        """
        Verifica que el manejador abre el circuito (setea el cache),
        registra el error y envía una notificación la primera vez.
        """
        event = GeminiApiRateLimitExceeded(tenant_id=self.tenant.id, error_details="Quota exceeded")
        
        # Mockear los repositorios
        mock_error_repo = MagicMock()
        mock_tenant_repo = MagicMock()
        
        # Configurar el mock para devolver el tenant cuando se busque
        mock_tenant_repo.get_by_id.return_value = self.tenant

        # Llamar al handler con los mocks inyectados
        handle_gemini_api_rate_limit_exceeded(
            event,
            error_repo=mock_error_repo,
            tenant_repo=mock_tenant_repo
        )

        # Verificar que el interruptor está abierto en el caché
        self.assertTrue(cache.get(self.cache_key), "El interruptor (cache key) debería estar activado.")

        # Verificar que se intentó registrar el error
        mock_error_repo.save.assert_called_once()

        # Verificar que se envió una notificación
        mock_send_notification.assert_called_once()

    def test_handler_does_nothing_if_circuit_is_already_open(self):
        """
        Verifica que si el interruptor ya está abierto, el manejador
        no realiza ninguna acción para evitar notificaciones duplicadas.
        """
        # Abrir el circuito manualmente
        cache.set(self.cache_key, True, timeout=60)

        event = GeminiApiRateLimitExceeded(tenant_id=self.tenant.id, error_details="Quota exceeded again")
        
        # Mockear los repositorios
        mock_error_repo = MagicMock()
        mock_tenant_repo = MagicMock()

        # Llamar al handler con los mocks inyectados
        handle_gemini_api_rate_limit_exceeded(
            event,
            error_repo=mock_error_repo,
            tenant_repo=mock_tenant_repo
        )

        # Verificar que no se realizaron acciones duplicadas
        mock_error_repo.save.assert_not_called()
        # No necesitamos mockear el servicio de notificación aquí porque la función debería retornar antes de llamarlo.



@pytest.mark.django_db
class TestCircuitBreakerEnforcement(TestCase):

    def setUp(self):
        # Setup tenant and necessary dependencies for AIProcessingApplicationService
        self.tenant = TenantModel.objects.create(name="AI Service Tenant", status="active")
        plan, _ = Plan.objects.get_or_create(name=PlanName.FREE.value)
        Subscription.objects.create(tenant=self.tenant, plan=plan, status="active")
        TenantConfigurationModel.objects.create(tenant=self.tenant)
        
        self.cache_key = f"tenant:{self.tenant.id}:gemini_rate_limited"
        cache.delete(self.cache_key)

        # Mock dependencies that are not under test
        self.mock_tenant_repo = MagicMock()
        self.mock_tenant_repo.find_by_id.return_value = self.tenant
        self.mock_tenant_service = MagicMock()
        self.mock_error_repo = MagicMock()

        self.ai_service = AIProcessingApplicationService(
            tenant_repository=self.mock_tenant_repo,
            tenant_application_service=self.mock_tenant_service,
            error_interaction_repository=self.mock_error_repo
        )

    @patch('core.ai_processing.application.services.EventBus.publish')
    @patch('core.ai_processing.application.services.AIModelProxy')
    def test_ai_analysis_is_skipped_if_circuit_is_open(self, mock_ai_proxy, mock_publish):
        """
        Verifica que el análisis de IA se salta y se publica un SagaStepFailed
        si el interruptor para el tenant está abierto.
        """
        # Abrir el circuito
        cache.set(self.cache_key, True, timeout=60)

        # Crear un evento mock para pasar al servicio
        mock_event = MagicMock()
        mock_event.tenant_id = self.tenant.id

        self.ai_service.analyze_message_for_saga(uuid.uuid4(), mock_event)

        # Verificar que se publicó el evento de fallo
        mock_publish.assert_called_once()
        published_event = mock_publish.call_args[0][0]
        self.assertEqual(published_event.step_name, "analyze_message_for_saga_circuit_breaker")

        # CRÍTICO: Verificar que no se intentó llamar a la API de IA
        # Accedemos a la instancia mockeada a través del mock de la clase
        mock_ai_proxy.return_value.analyze_text.assert_not_called()

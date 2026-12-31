from django.apps import AppConfig


class RoutingEscalationConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core.routing_escalation'

    def ready(self):
        # Importar los event handlers para registrarlos
        from .application import event_handlers
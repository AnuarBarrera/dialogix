from django.apps import AppConfig

class ConversationManagementConfig(AppConfig):
    name = 'core.conversation_management'
    verbose_name = 'Conversation Management'

    def ready(self):
        # Import models to ensure they are discovered by Django
        from .infrastructure import models
        # Registrar manejadores de sagas
        from .sagas.message_processing_saga import register_saga_handlers
        register_saga_handlers()
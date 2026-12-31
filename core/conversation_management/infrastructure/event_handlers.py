def handle_message_added_event(event_data):
    """Maneja el evento MessageAdded."""
    print(f"[EventHandler] MessageAdded event received: {event_data}")
    # Aquí se podría invocar a la capa de aplicación de AI Processing
    # Por ejemplo: ai_processing_service.process_message(event_data['message_id'])

def handle_conversation_escalated_event(event_data):
    """Maneja el evento ConversationEscalated."""
    print(f"[EventHandler] ConversationEscalated event received: {event_data}")
    # Aquí se podría notificar a un sistema de enrutamiento o a un agente humano

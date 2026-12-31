def handle_message_analyzed_event(event_data):
    """Maneja el evento MessageAnalyzed."""
    print(f"[EventHandler] MessageAnalyzed event received: {event_data}")

def handle_response_generated_event(event_data):
    """Maneja el evento ResponseGenerated."""
    print(f"[EventHandler] ResponseGenerated event received: {event_data}")

def handle_ai_model_changed_event(event_data):
    """Maneja el evento AIModelChanged."""
    print(f"[EventHandler] AIModelChanged event received: {event_data}")

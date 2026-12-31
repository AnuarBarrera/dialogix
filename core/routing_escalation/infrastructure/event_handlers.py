def handle_message_routed_event(event_data):
    """Maneja el evento MessageRouted."""
    print(f"[EventHandler] MessageRouted event received: {event_data}")

def handle_escalation_case_created_event(event_data):
    """Maneja el evento EscalationCaseCreated."""
    print(f"[EventHandler] EscalationCaseCreated event received: {event_data}")

def handle_case_resolved_event(event_data):
    """Maneja el evento CaseResolved."""
    print(f"[EventHandler] CaseResolved event received: {event_data}")

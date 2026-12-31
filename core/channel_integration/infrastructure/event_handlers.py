def handle_channel_connected_event(event_data):
    """Maneja el evento ChannelConnected."""
    print(f"[EventHandler] ChannelConnected event received: {event_data}")

def handle_channel_disconnected_event(event_data):
    """Maneja el evento ChannelDisconnected."""
    print(f"[EventHandler] ChannelDisconnected event received: {event_data}")

def handle_message_sent_event(event_data):
    """Maneja el evento MessageSent."""
    print(f"[EventHandler] MessageSent event received: {event_data}")

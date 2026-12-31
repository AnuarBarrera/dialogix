
from ..domain.ports import ChannelAdapter
from .adapters import GmailAdapter, WebhookAdapter

class ChannelAdapterFactory:
    _adapters = {
        "gmail": GmailAdapter,
        "webhook": WebhookAdapter,
        "email": GmailAdapter,
    }

    @classmethod
    def create_adapter(cls, channel_type: str) -> ChannelAdapter:
        """
        Factory Method para crear una instancia de un adaptador de canal.
        """
        adapter_class = cls._adapters.get(channel_type.lower())
        if not adapter_class:
            raise ValueError(f"El tipo de canal '{channel_type}' no es soportado.")
        return adapter_class()

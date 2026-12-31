from core.channel_integration.domain.entities import Channel, Customer
from core.channel_integration.domain.value_objects import ChannelConfiguration, ContactInfo
from typing import Optional, Dict, Any

class ChannelManager:
    def __init__(self, channel_repository, customer_repository):
        self.channel_repository = channel_repository
        self.customer_repository = customer_repository

    def connect_new_channel(self, channel_id: str, channel_type: str, config: Dict[str, Any], tenant_id: str):
        channel = Channel(
            channel_id=channel_id,
            type=channel_type,
            configuration=config,
            status="disconnected",
            rate_limits={}, # Se podría obtener de la configuración o del tipo de canal
            tenant_id=tenant_id
        )
        channel_aggregate = ChannelAggregate(channel)
        channel_aggregate.connect_channel()
        self.channel_repository.save(channel_aggregate.channel)
        return channel_aggregate.channel

    def send_message_through_channel(self, channel_id: str, recipient: str, message_content: str) -> bool:
        channel = self.channel_repository.get(channel_id)
        if not channel:
            raise ValueError(f"Channel with ID {channel_id} not found.")
        channel_aggregate = ChannelAggregate(channel)
        success = channel_aggregate.send_message(recipient, message_content)
        self.channel_repository.save(channel_aggregate.channel)
        return success

class CustomerIdentificationService:
    def __init__(self, customer_repository):
        self.customer_repository = customer_repository

    def identify_or_create_customer(self, tenant_id: str, contact_info: ContactInfo) -> Customer:
        # Regla de negocio: Deduplicar clientes usando múltiples identificadores
        # Buscar por email, teléfono, o ID de canal antes de crear
        existing_customer = self.customer_repository.find_by_contact_info(tenant_id, contact_info)
        if existing_customer:
            print(f"Cliente existente encontrado: {existing_customer.customer_id}")
            return existing_customer
        else:
            new_customer = Customer(
                customer_id="cust-" + str(hash(f"{tenant_id}-{contact_info.email}-{contact_info.phone}")),
                contact_info=contact_info.__dict__,
                preferred_channel=None,
                conversation_history=[],
                tenant_id=tenant_id
            )
            customer_aggregate = CustomerAggregate(new_customer)
            customer_aggregate.register_customer(contact_info)
            self.customer_repository.save(customer_aggregate.customer)
            print(f"Nuevo cliente creado: {new_customer.customer_id}")
            return new_customer

    def get_customer_preferred_channel(self, customer_id: str) -> Optional[str]:
        customer = self.customer_repository.get(customer_id)
        if customer:
            return customer.preferred_channel
        return None

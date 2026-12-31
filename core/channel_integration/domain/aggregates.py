from core.channel_integration.domain.entities import Channel, Customer
from core.channel_integration.domain.value_objects import ChannelConfiguration, ContactInfo, RateLimits
from typing import Optional

class ChannelAggregate:
    def __init__(self, channel: Channel):
        self._channel = channel

    @property
    def channel(self) -> Channel:
        return self._channel

    def connect_channel(self):
        # Regla de negocio: Un canal debe tener configuración válida para estar activo
        if not self._channel.validate_config():
            raise ValueError("Channel configuration is invalid.")
        self._channel.connect()

    def disconnect_channel(self):
        self._channel.disconnect()

    def send_message(self, recipient: str, message_content: str) -> bool:
        # Regla de negocio: Respetar límites de API de cada canal
        # Lógica de verificación de rate limits aquí
        if not self._channel.send_message(recipient, message_content):
            # Regla de negocio: Reintentar envío de mensajes fallidos
            print(f"Fallo en envío de mensaje a {recipient} por {self._channel.type}. Reintentando...")
            # Lógica de reintento con backoff exponencial
            return False
        return True

    def update_channel_config(self, config: ChannelConfiguration):
        print(f"Actualizando configuración del canal {self._channel.channel_id}...")
        self._channel.configuration = config.settings
        if not self._channel.validate_config():
            raise ValueError("Updated channel configuration is invalid.")

class CustomerAggregate:
    def __init__(self, customer: Customer):
        self._customer = customer

    @property
    def customer(self) -> Customer:
        return self._customer

    def register_customer(self, contact_info: ContactInfo):
        # Regla de negocio: Customer debe tener al menos un método de contacto válido
        if not contact_info.email and not contact_info.phone and not contact_info.channel_specific_ids:
            raise ValueError("Customer must have at least one valid contact method.")
        self._customer.contact_info = contact_info.__dict__ # Convertir a dict para JSONField
        # Regla de negocio: Evitar clientes duplicados usando múltiples identificadores
        # Esta lógica de deduplicación es compleja y podría involucrar un servicio de dominio
        print(f"Registrando cliente con info: {contact_info}...")

    def update_customer_info(self, new_contact_info: ContactInfo):
        self._customer.contact_info.update(new_contact_info.__dict__)
        print(f"Actualizando info de contacto para cliente {self._customer.customer_id}...")

    def set_preferences(self, preferred_channel: str):
        self._customer.preferred_channel = preferred_channel
        # Regla de negocio: Preferencias de canal deben ser válidas
        print(f"Estableciendo canal preferido para cliente {self._customer.customer_id}: {preferred_channel}")

    def merge_customers(self, other_customer_aggregate: 'CustomerAggregate'):
        print(f"Fusionando cliente {self._customer.customer_id} con {other_customer_aggregate.customer.customer_id}")
        # Lógica de fusión real

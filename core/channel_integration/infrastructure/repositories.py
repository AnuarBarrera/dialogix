import uuid
from typing import Optional

from core.channel_integration.domain.entities import Channel, Customer
from core.channel_integration.domain.repositories import ChannelRepository, CustomerRepository
from core.channel_integration.domain.value_objects import ChannelType, ChannelConfiguration, ContactInfo
from core.channel_integration.infrastructure.models import ChannelModel, CustomerModel

class DjangoChannelRepository(ChannelRepository):
    def save(self, channel: Channel) -> None:
        model, _ = ChannelModel.objects.update_or_create(
            id=channel.id,
            defaults={
                "tenant_id": channel.tenant_id,
                "type": channel.type.value,
                "configuration": {"api_key": channel.configuration.api_key, "api_secret": channel.configuration.api_secret},
                "is_active": channel.is_active,
            }
        )

    def find_by_id(self, channel_id: uuid.UUID) -> Optional[Channel]:
        try:
            model = ChannelModel.objects.get(id=channel_id)
            return Channel(
                id=model.id,
                tenant_id=model.tenant_id,
                type=ChannelType(model.type),
                configuration=ChannelConfiguration(**model.configuration),
                credentials=model.credentials,
                is_active=model.is_active
            )
        except ChannelModel.DoesNotExist:
            return None

    def find_by_type_and_tenant(self, channel_type: ChannelType, tenant_id: uuid.UUID) -> Optional[Channel]:
        try:
            model = ChannelModel.objects.filter(type=channel_type.value, tenant_id=tenant_id).first()
            if model:
                return Channel(
                    id=model.id,
                    tenant_id=model.tenant_id,
                    type=ChannelType(model.type),
                    configuration=ChannelConfiguration(**model.configuration),
                    credentials=model.credentials, # Incluir credenciales aquí también
                    is_active=model.is_active
                )
            return None
        except ChannelModel.DoesNotExist:
            return None

class DjangoCustomerRepository(CustomerRepository):
    def save(self, customer: Customer) -> None:
        # Convertir la lista de ContactInfo a un diccionario para el JSONField
        contact_info_dict = {f"contact_{i}": c.value for i, c in enumerate(customer.contact_info)} if customer.contact_info else {}
        # Si solo hay un contacto y es un email, guardarlo directamente como 'email'
        if len(customer.contact_info) == 1 and "@" in customer.contact_info[0].value:
            contact_info_dict = {"email": customer.contact_info[0].value}
        elif not customer.contact_info:
            contact_info_dict = {}

        model, _ = CustomerModel.objects.update_or_create(
            id=customer.id,
            defaults={
                "tenant_id": customer.tenant_id,
                "name": customer.name,
                "contact_info": contact_info_dict,
            }
        )

    def find_by_id(self, customer_id: uuid.UUID) -> Optional[Customer]:
        try:
            model = CustomerModel.objects.get(id=customer_id)
            return Customer(
                id=model.id,
                tenant_id=model.tenant_id,
                name=model.name,
                contact_info=[
                ContactInfo(value=model.contact_info.get('email'))
            ] if isinstance(model.contact_info, dict) and model.contact_info.get('email') else (
                [ContactInfo(value=v) for v in model.contact_info] if isinstance(model.contact_info, list) else []
            )
            )
        except CustomerModel.DoesNotExist:
            return None

    def find_by_contact(self, tenant_id: uuid.UUID, contact_value: str) -> Optional[Customer]:
        try:
            # Buscar por el valor del contacto dentro del campo JSON 'contact_info'
            # Asumimos que el contacto principal es un email y se guarda bajo la clave 'email'
            model = CustomerModel.objects.get(tenant_id=tenant_id, contact_info__email=contact_value)
            return Customer(
                id=model.id,
                tenant_id=model.tenant_id,
                name=model.name,
                contact_info=[ContactInfo(value=model.contact_info.get('email'))] if model.contact_info.get('email') else []
            )
        except CustomerModel.DoesNotExist:
            return None

    def find_by_contact_value_and_tenant(self, tenant_id: uuid.UUID, contact_value: str) -> Optional[Customer]:
        try:
            # Buscar por el valor del contacto dentro del campo JSON 'contact_info'
            # Asumimos que el contacto principal es un email y se guarda bajo la clave 'email'
            model = CustomerModel.objects.get(tenant_id=tenant_id, contact_info__email=contact_value)
            return Customer(
                id=model.id,
                tenant_id=model.tenant_id,
                name=model.name,
                contact_info=[ContactInfo(value=model.contact_info.get('email'))] if model.contact_info.get('email') else []
            )
        except CustomerModel.DoesNotExist:
            return None
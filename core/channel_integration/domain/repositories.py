from abc import ABC, abstractmethod
import uuid
from typing import Optional

from core.channel_integration.domain.entities import Channel, Customer

class ChannelRepository(ABC):
    @abstractmethod
    def save(self, channel: Channel) -> None:
        pass

    @abstractmethod
    def find_by_id(self, channel_id: uuid.UUID) -> Optional[Channel]:
        pass

class CustomerRepository(ABC):
    @abstractmethod
    def save(self, customer: Customer) -> None:
        pass

    @abstractmethod
    def find_by_id(self, customer_id: uuid.UUID) -> Optional[Customer]:
        pass

    @abstractmethod
    def find_by_contact(self, tenant_id: uuid.UUID, contact_value: str) -> Optional[Customer]:
        pass

    @abstractmethod
    def find_by_contact_value_and_tenant(self, tenant_id: uuid.UUID, contact_value: str) -> Optional[Customer]:
        pass

import abc
import uuid
from typing import Optional, List

from .entities import AIModel


class IAIModelRepository(abc.ABC):
    @abc.abstractmethod
    def save(self, model: AIModel) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def find_by_id(self, model_id: uuid.UUID) -> Optional[AIModel]:
        raise NotImplementedError

    @abc.abstractmethod
    def find_active_by_tenant(self, tenant_id: uuid.UUID) -> Optional[AIModel]:
        raise NotImplementedError

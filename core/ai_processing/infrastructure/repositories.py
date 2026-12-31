import uuid
from typing import Optional

from ..domain.entities import AIModel
from ..domain.repositories import IAIModelRepository
from ..domain.value_objects import AIProvider, ModelConfiguration
from .models import AIModelModel


class DjangoAIModelRepository(IAIModelRepository):
    def save(self, model: AIModel) -> None:
        AIModelModel.objects.update_or_create(
            id=model.model_id,
            defaults={
                "tenant_id": model.tenant_id,
                "provider": model.provider.value,
                "model_name": model.config.model_name,
                "temperature": model.config.temperature,
                "max_tokens": model.config.max_tokens,
                "is_active": model.is_active,
                "cost_per_request": model.cost_per_request,
            },
        )

    def find_by_id(self, model_id: uuid.UUID) -> Optional[AIModel]:
        try:
            model_orm = AIModelModel.objects.get(id=model_id)
            return self._to_domain(model_orm)
        except AIModelModel.DoesNotExist:
            return None

    def find_active_by_tenant(self, tenant_id: uuid.UUID) -> Optional[AIModel]:
        try:
            model_orm = AIModelModel.objects.get(tenant_id=tenant_id, is_active=True)
            return self._to_domain(model_orm)
        except AIModelModel.DoesNotExist:
            return None

    def _to_domain(self, model_orm: AIModelModel) -> AIModel:
        return AIModel(
            model_id=model_orm.id,
            tenant_id=model_orm.tenant_id,
            provider=AIProvider(model_orm.provider),
            config=ModelConfiguration(
                model_name=model_orm.model_name,
                temperature=model_orm.temperature,
                max_tokens=model_orm.max_tokens,
            ),
            is_active=model_orm.is_active,
            cost_per_request=model_orm.cost_per_request,
        )
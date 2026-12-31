import pytest
from decimal import Decimal

from ..domain.entities import AIModel
from ..domain.value_objects import AIProvider, ModelConfiguration


def test_create_ai_model():
    model = AIModel(
        provider=AIProvider.GEMINI,
        config=ModelConfiguration(model_name="gemini-pro"),
        cost_per_request=Decimal("0.002"),
    )
    assert model.provider == AIProvider.GEMINI
    assert model.config.model_name == "gemini-pro"


def test_estimate_cost():
    model = AIModel(cost_per_request=Decimal("0.01"))
    assert model.estimate_cost(10) == Decimal("0.10")

import pytest
from unittest.mock import patch, MagicMock
from core.ai_processing.infrastructure.adapters import GeminiAdapter
import os

@pytest.fixture
def gemini_adapter():
    """Fixture to provide a GeminiAdapter instance."""
    # No need to mock environment variables anymore as the key is passed directly.
    return GeminiAdapter()

@patch('core.ai_processing.infrastructure.adapters.genai.GenerativeModel')
def test_analyze_text_success(MockGenerativeModel, gemini_adapter):
    """
    Tests that analyze_text correctly calls the Gemini API and parses the JSON response.
    """
    # Arrange
    mock_model_instance = MockGenerativeModel.return_value
    mock_response = MagicMock()
    mock_response.text = '```json\n{"intent": "test_intent", "entities": {"product": "SaaS"}, "confidence": 0.9, "provider": "gemini"}\n```'
    mock_model_instance.generate_content.return_value = mock_response
    
    # Act
    # Pass a dummy api_key, as it's now required by the method.
    result = gemini_adapter.analyze_text("test text", api_key="dummy_key")

    # Assert
    mock_model_instance.generate_content.assert_called_once()
    assert result["intent"] == "test_intent"
    assert result["entities"]["product"] == "SaaS"
    assert result["confidence"] == 0.9

@patch('core.ai_processing.infrastructure.adapters.genai.GenerativeModel')
def test_generate_response_success(MockGenerativeModel, gemini_adapter):
    """
    Tests that generate_response correctly calls the Gemini API and returns the text.
    """
    # Arrange
    mock_model_instance = MockGenerativeModel.return_value
    mock_response = MagicMock()
    mock_response.text = "This is a test response."
    mock_model_instance.generate_content.return_value = mock_response

    # Act
    # Pass a dummy api_key
    result = gemini_adapter.generate_response("test prompt", api_key="dummy_key")

    # Assert
    mock_model_instance.generate_content.assert_called_once()
    assert result == "This is a test response."


def test_gemini_adapter_no_api_key():
    """
    Tests that the GeminiAdapter's methods raise a ValueError if the API key is not provided.
    """
    adapter = GeminiAdapter()
    with pytest.raises(ValueError, match="Gemini API key must be provided."):
        # The error is now raised when the method is called, not on instantiation.
        adapter.generate_response("some prompt", api_key=None)
    
    with pytest.raises(ValueError, match="Gemini API key must be provided."):
        adapter.analyze_text("some text", api_key="")


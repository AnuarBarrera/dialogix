import os
import json
import time
import random
import google.generativeai as genai
from google.api_core import exceptions as google_exceptions
from typing import Dict, Any
from core.ai_processing.domain.ports import AIModelAdapter

# --- Concrete Adapters (Implementations of the Bridge) ---

class GeminiAdapter(AIModelAdapter):
    """
    Adaptador concreto para el API de Gemini.
    Implementa la lógica específica para interactuar con este proveedor.
    """
    @property
    def provider(self) -> str:
        return "gemini"

    def _configure_generative_model(self, api_key: str, model_name: str = 'gemini-2.5-flash'):
        if not api_key:
            raise ValueError("Gemini API key must be provided.")
        genai.configure(api_key=api_key)
        return genai.GenerativeModel(model_name)

    def analyze_text(self, text: str, api_key: str, model_name: str = 'gemini-2.5-flash') -> Dict[str, Any]:
        """
        Analiza un texto para extraer información como intención y entidades.
        Utiliza un prompt específico para guiar al modelo.
        """
        print(f"DEBUG: Analizando texto con GeminiAdapter: '{text[:30]}...'")
        model = self._configure_generative_model(api_key, model_name)
        
        prompt = f"""
        Analiza el siguiente texto en español y extrae la intención principal y cualquier entidad relevante.
        El texto es: "{text}"

        Responde SOLO con un objeto JSON con las siguientes claves:
        - "intent": una cadena de texto que describa la intención en español (ej. "saludo", "consulta_ventas", "soporte_tecnico").
        - "entities": un objeto con las entidades encontradas (ej. {{"nombre_producto": "Chatbot Pro"}}).
        - "confidence": un número flotante entre 0 y 1.
        - "provider": "gemini".

        Ejemplo de respuesta:
        {{
            "intent": "consulta_ventas",
            "entities": {{"producto": "Plataforma SaaS"}},
            "confidence": 0.85,
            "provider": "gemini"
        }}
        """
        
        try:
            response = model.generate_content(prompt)
            cleaned_response = response.text.strip().replace('```json', '').replace('```', '').strip()
            return json.loads(cleaned_response)
        except Exception as e:
            print(f"Error al analizar con Gemini: {e}")
            return {
                "intent": "analysis_failed",
                "entities": {},
                "confidence": 0.0,
                "provider": "gemini_error"
            }

    def generate_response(self, prompt: str, api_key: str, model_name: str = 'gemini-2.5-flash') -> str:
        """
        Genera una respuesta de texto basada en un prompt usando Gemini.
        Incluye una estrategia de reintentos con backoff exponencial para manejar errores de límite de tasa.
        """
        print(f"DEBUG: Generando respuesta con GeminiAdapter para prompt: '{prompt[:30]}...'")
        model = self._configure_generative_model(api_key, model_name)
        
        max_retries = 3
        base_delay = 2

        for attempt in range(max_retries):
            try:
                response = model.generate_content(prompt)
                return response.text
            except google_exceptions.ResourceExhausted as e:
                if attempt < max_retries - 1:
                    backoff_time = base_delay * (2 ** attempt)
                    jitter = random.uniform(0, backoff_time * 0.1)
                    wait_time = backoff_time + jitter
                    
                    print(f"ADAPTER WARNING: Límite de tasa de API alcanzado. Reintentando en {wait_time:.2f} segundos... (Intento {attempt + 1}/{max_retries})")
                    time.sleep(wait_time)
                else:
                    print(f"ADAPTER ERROR: Límite de tasa de API alcanzado. Se superó el número máximo de reintentos ({max_retries}).")
                    return "Disculpa, no pudimos procesar tu solicitud en este momento. Por favor, inténtalo de nuevo más tarde."
            except Exception as e:
                print(f"Error al generar respuesta con Gemini: {e}")
                return "Disculpa, no pudimos procesar tu solicitud en este momento. Por favor, inténtalo de nuevo más tarde."

        return "Disculpa, no pudimos procesar tu solicitud en este momento. Por favor, inténtalo de nuevo más tarde."


class ClaudeAdapter(AIModelAdapter):
    """
    Adaptador concreto para el API de Claude.
    """
    @property
    def provider(self) -> str:
        return "claude"

    def analyze_text(self, text: str, api_key: str = None) -> Dict[str, Any]:
        """
        Simula el análisis de texto con Claude.
        """
        print(f"DEBUG: Analizando texto con ClaudeAdapter: '{text[:30]}...'")
        return {
            "intent": "greeting" if "hello" in text.lower() else "general_query",
            "entities": {},
            "confidence": 0.92,
            "provider": "claude"
        }

    def generate_response(self, prompt: str, api_key: str = None) -> str:
        """
        Simula la generación de respuesta con Claude.
        """
        print(f"DEBUG: Generando respuesta con ClaudeAdapter para prompt: '{prompt[:30]}...'")
        return f"Respuesta simulada de Claude para: '{prompt}'"

class MockAIAdapter(AIModelAdapter):
    """
    Adaptador mock para pruebas.
    """
    @property
    def provider(self) -> str:
        return "mock"

    def analyze_text(self, text: str, api_key: str = None) -> Dict[str, Any]:
        """
        Simula el análisis de texto para pruebas.
        """
        return {
            "intent": "test_intent",
            "entities": {"test_entity": "test_value"},
            "confidence": 1.0,
            "provider": "mock"
        }

    def generate_response(self, prompt: str, api_key: str = None) -> str:
        """
        Simula la generación de respuesta para pruebas.
        """
        return "Mock response"

# --- Proxy ---

class AIModelProxy(AIModelAdapter):
    """
    Proxy que gestiona el acceso a los diferentes adaptadores de IA.
    Puede implementar lógica de balanceo de carga, failover, caching, etc.
    """
    @property
    def provider(self) -> str:
        return self._current_adapter.provider
        
    def __init__(self, default_provider: str = "gemini"):
        self._adapters = {
            "gemini": GeminiAdapter(),
            "claude": ClaudeAdapter(),
            "mock": MockAIAdapter()
        }
        self.set_provider(default_provider)

    def set_provider(self, provider: str):
        """
        Cambia el proveedor de IA activo.
        """
        if provider not in self._adapters:
            raise ValueError(f"Proveedor de IA no soportado: {provider}")
        print(f"DEBUG: AIModelProxy cambiando al proveedor: {provider}")
        self._current_adapter = self._adapters[provider]

    def analyze_text(self, text: str, api_key: str, model_name: str = None) -> Dict[str, Any]:
        """
        Delega el análisis al adaptador actual.
        Aquí se podría añadir lógica de failover.
        """
        try:
            if self._current_adapter.__class__.__name__ == "GeminiAdapter" and model_name:
                return self._current_adapter.analyze_text(text, api_key=api_key, model_name=model_name)
            else:
                return self._current_adapter.analyze_text(text, api_key=api_key)
        except Exception as e:
            print(f"Error en el proxy ({self._current_adapter.__class__.__name__}): {e}")
            # Lógica de Failover: intentar con otro proveedor
            if self._current_adapter.__class__.__name__ == "GeminiAdapter":
                print("Failover: Intentando con Claude...")
                self.set_provider("claude")
                return self._current_adapter.analyze_text(text, api_key=api_key)
            raise # Si el failover también falla, relanzar la excepción

    def generate_response(self, prompt: str, api_key: str, model_name: str = None) -> str:
        """
        Delega la generación de respuesta al adaptador actual.
        """
        try:
            if self._current_adapter.__class__.__name__ == "GeminiAdapter" and model_name:
                return self._current_adapter.generate_response(prompt, api_key=api_key, model_name=model_name)
            else:
                return self._current_adapter.generate_response(prompt, api_key=api_key)
        except Exception as e:
            print(f"Error en el proxy ({self._current_adapter.__class__.__name__}): {e}")
            # Lógica de Failover
            if self._current_adapter.__class__.__name__ == "GeminiAdapter":
                print("Failover: Intentando con Claude...")
                self.set_provider("claude")
                return self._current_adapter.generate_response(prompt, api_key=api_key)
            raise
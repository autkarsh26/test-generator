"""Ollama LLM provider."""

from typing import List, Dict, Any
import requests

from app.domain.interfaces.llm_provider import LLMProvider
from app.config.settings import settings


class OllamaProvider(LLMProvider):
    """LLM provider using Ollama."""
    
    def __init__(self, model_name: str = None, base_url: str = None):
        self.model_name = model_name or settings.ollama_model
        self.base_url = base_url or settings.ollama_base_url
    
    def generate(self, prompt: str, **kwargs) -> str:
        """Generate text from a prompt."""
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens", 2000)
        
        response = requests.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model_name,
                "prompt": prompt,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False
            },
            timeout=120
        )
        response.raise_for_status()
        return response.json().get("response", "")
    
    def generate_with_messages(self, messages: List[Dict[str, Any]], **kwargs) -> str:
        """Generate text from a message history."""
        # Convert messages to Ollama format
        prompt = self._messages_to_prompt(messages)
        return self.generate(prompt, **kwargs)
    
    def _messages_to_prompt(self, messages: List[Dict[str, Any]]) -> str:
        """Convert messages to a prompt string."""
        prompt_parts = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                prompt_parts.append(f"System: {content}")
            elif role == "user":
                prompt_parts.append(f"User: {content}")
            elif role == "assistant":
                prompt_parts.append(f"Assistant: {content}")
        
        prompt_parts.append("Assistant:")
        return "\n\n".join(prompt_parts)
    
    def get_model_name(self) -> str:
        """Get the model name."""
        return self.model_name
    
    def is_available(self) -> bool:
        """Check if the provider is available."""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception:
            return False
"""OpenAI LLM provider."""

from typing import List, Dict, Any
from openai import OpenAI

from app.domain.interfaces.llm_provider import LLMProvider
from app.config.secrets import secrets
from app.config.settings import settings


class OpenAIProvider(LLMProvider):
    """LLM provider using OpenAI."""
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.openai_model
        self.client = OpenAI(api_key=secrets.openai_api_key)
    
    def generate(self, prompt: str, **kwargs) -> str:
        """Generate text from a prompt."""
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens", 2000)
        
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        return response.choices[0].message.content
    
    def generate_with_messages(self, messages: List[Dict[str, Any]], **kwargs) -> str:
        """Generate text from a message history."""
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens", 2000)
        
        # Convert messages to OpenAI format
        openai_messages = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            openai_messages.append({"role": role, "content": content})
        
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=openai_messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        return response.choices[0].message.content
    
    def get_model_name(self) -> str:
        """Get the model name."""
        return self.model_name
    
    def is_available(self) -> bool:
        """Check if the provider is available."""
        if not secrets.openai_api_key:
            return False
        
        try:
            # Try a minimal request
            self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": "test"}],
                max_tokens=1
            )
            return True
        except Exception:
            return False
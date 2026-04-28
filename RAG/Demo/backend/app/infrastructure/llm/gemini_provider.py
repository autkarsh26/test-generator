"""Google Gemini LLM provider."""

from typing import List, Dict, Any
import google.generativeai as genai

from app.domain.interfaces.llm_provider import LLMProvider
from app.config.secrets import secrets


class GeminiProvider(LLMProvider):
    """LLM provider using Google Gemini."""
    
    def __init__(self, model_name: str = "gemini-pro"):
        self.model_name = model_name
        if secrets.google_api_key:
            genai.configure(api_key=secrets.google_api_key)
    
    def generate(self, prompt: str, **kwargs) -> str:
        """Generate text from a prompt."""
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens", 2000)
        
        model = genai.GenerativeModel(self.model_name)
        
        generation_config = {
            "temperature": temperature,
            "max_output_tokens": max_tokens,
        }
        
        response = model.generate_content(
            prompt,
            generation_config=generation_config
        )
        
        return response.text
    
    def generate_with_messages(self, messages: List[Dict[str, Any]], **kwargs) -> str:
        """Generate text from a message history."""
        # Convert messages to Gemini format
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
        if not secrets.google_api_key:
            return False
        
        try:
            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content("test", max_tokens=1)
            return True
        except Exception:
            return False
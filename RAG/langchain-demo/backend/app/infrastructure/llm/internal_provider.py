"""Internal LLM provider."""

from typing import List, Dict, Any

from app.domain.interfaces.llm_provider import LLMProvider


class InternalProvider(LLMProvider):
    """LLM provider for internal models."""
    
    def __init__(self, model_name: str = "internal-model", base_url: str = None):
        self.model_name = model_name
        self.base_url = base_url or "http://localhost:8001"
    
    def generate(self, prompt: str, **kwargs) -> str:
        """Generate text from a prompt."""
        # TODO: Implement actual internal model call
        return f"Internal model response for: {prompt[:50]}..."
    
    def generate_with_messages(self, messages: List[Dict[str, Any]], **kwargs) -> str:
        """Generate text from a message history."""
        # Convert messages to prompt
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
        # TODO: Implement actual availability check
        return False
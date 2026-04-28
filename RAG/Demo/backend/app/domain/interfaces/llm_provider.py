"""LLM provider interface for language model interactions."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    def generate(
        self, 
        prompt: str, 
        **kwargs
    ) -> str:
        """
        Generate text from a prompt.
        
        Args:
            prompt: Input prompt
            **kwargs: Additional generation parameters
            
        Returns:
            Generated text
        """
        pass
    
    @abstractmethod
    def generate_with_messages(
        self, 
        messages: List[Dict[str, Any]], 
        **kwargs
    ) -> str:
        """
        Generate text from a message history.
        
        Args:
            messages: List of message dictionaries
            **kwargs: Additional generation parameters
            
        Returns:
            Generated text
        """
        pass
    
    @abstractmethod
    def get_model_name(self) -> str:
        """
        Get the model name.
        
        Returns:
            Model name
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if the provider is available.
        
        Returns:
            True if available, False otherwise
        """
        pass


class LanguageModelProvider(LLMProvider):
    """Interface for language model providers."""
    
    def generate(self, prompt: str, **kwargs) -> str:
        """Generate text from a prompt."""
        raise NotImplementedError
    
    def generate_with_messages(self, messages: List[Dict[str, Any]], **kwargs) -> str:
        """Generate text from a message history."""
        raise NotImplementedError
    
    def get_model_name(self) -> str:
        """Get the model name."""
        raise NotImplementedError
    
    def is_available(self) -> bool:
        """Check if the provider is available."""
        raise NotImplementedError
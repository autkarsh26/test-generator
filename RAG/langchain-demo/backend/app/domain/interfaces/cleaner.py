"""Cleaner interface for text cleaning."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any


class Cleaner(ABC):
    """Abstract base class for text cleaners."""
    
    @abstractmethod
    def clean(self, text: str, **kwargs) -> str:
        """
        Clean text content.
        
        Args:
            text: Text to clean
            **kwargs: Additional cleaner-specific parameters
            
        Returns:
            Cleaned text
        """
        pass
    
    @abstractmethod
    def clean_batch(self, texts: List[str], **kwargs) -> List[str]:
        """
        Clean multiple texts.
        
        Args:
            texts: List of texts to clean
            **kwargs: Additional cleaner-specific parameters
            
        Returns:
            List of cleaned texts
        """
        pass


class TextCleaner(Cleaner):
    """Interface for cleaning text content."""
    
    def clean(self, text: str, **kwargs) -> str:
        """Clean text content."""
        raise NotImplementedError
    
    def clean_batch(self, texts: List[str], **kwargs) -> List[str]:
        """Clean multiple texts."""
        raise NotImplementedError
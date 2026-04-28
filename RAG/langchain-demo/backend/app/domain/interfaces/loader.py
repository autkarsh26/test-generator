"""Loader interface for document ingestion."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class Loader(ABC):
    """Abstract base class for document loaders."""
    
    @abstractmethod
    def load(self, source_path: str, **kwargs) -> List[Dict[str, Any]]:
        """
        Load documents from a source.
        
        Args:
            source_path: Path or URL to the source
            **kwargs: Additional loader-specific parameters
            
        Returns:
            List of loaded documents
        """
        pass
    
    @abstractmethod
    def validate_source(self, source_path: str) -> bool:
        """
        Validate if the source is accessible.
        
        Args:
            source_path: Path or URL to validate
            
        Returns:
            True if source is valid, False otherwise
        """
        pass
    
    @abstractmethod
    def get_supported_types(self) -> List[str]:
        """
        Get list of supported file/source types.
        
        Returns:
            List of supported types
        """
        pass


class DocumentLoader(Loader):
    """Interface for loading documents from various sources."""
    
    def load(self, source_path: str, **kwargs) -> List[Dict[str, Any]]:
        """Load documents from a source."""
        raise NotImplementedError
    
    def validate_source(self, source_path: str) -> bool:
        """Validate if the source is accessible."""
        raise NotImplementedError
    
    def get_supported_types(self) -> List[str]:
        """Get list of supported file/source types."""
        raise NotImplementedError
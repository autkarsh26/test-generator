"""Splitter interface for text chunking."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class Splitter(ABC):
    """Abstract base class for text splitters."""
    
    @abstractmethod
    def split(self, text: str, **kwargs) -> List[Dict[str, Any]]:
        """
        Split text into chunks.
        
        Args:
            text: Text to split
            **kwargs: Additional splitter-specific parameters
            
        Returns:
            List of text chunks with metadata
        """
        pass
    
    @abstractmethod
    def split_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[Dict[str, Any]]:
        """
        Split multiple documents.
        
        Args:
            documents: List of documents to split
            **kwargs: Additional splitter-specific parameters
            
        Returns:
            List of document chunks
        """
        pass


class TextSplitter(Splitter):
    """Interface for splitting text into chunks."""
    
    def split(self, text: str, **kwargs) -> List[Dict[str, Any]]:
        """Split text into chunks."""
        raise NotImplementedError
    
    def split_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[Dict[str, Any]]:
        """Split multiple documents."""
        raise NotImplementedError
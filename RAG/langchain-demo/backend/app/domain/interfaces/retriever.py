"""Retriever interface for document retrieval."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class Retriever(ABC):
    """Abstract base class for retrievers."""
    
    @abstractmethod
    def retrieve(
        self, 
        query: str, 
        k: int = 5, 
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents.
        
        Args:
            query: Query text
            k: Number of results to return
            filter: Optional metadata filter
            **kwargs: Additional retrieval parameters
            
        Returns:
            List of relevant documents
        """
        pass
    
    @abstractmethod
    def retrieve_with_scores(
        self, 
        query: str, 
        k: int = 5, 
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[tuple[Dict[str, Any], float]]:
        """
        Retrieve relevant documents with similarity scores.
        
        Args:
            query: Query text
            k: Number of results to return
            filter: Optional metadata filter
            **kwargs: Additional retrieval parameters
            
        Returns:
            List of tuples (document, score)
        """
        pass


class DocumentRetriever(Retriever):
    """Interface for document retrieval."""
    
    def retrieve(
        self, 
        query: str, 
        k: int = 5, 
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant documents."""
        raise NotImplementedError
    
    def retrieve_with_scores(
        self, 
        query: str, 
        k: int = 5, 
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[tuple[Dict[str, Any], float]]:
        """Retrieve relevant documents with similarity scores."""
        raise NotImplementedError
"""Vector store interface for document storage and retrieval."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class VectorStore(ABC):
    """Abstract base class for vector stores."""
    
    @abstractmethod
    def add_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[str]:
        """
        Add documents to the vector store.
        
        Args:
            documents: List of documents to add
            **kwargs: Additional store-specific parameters
            
        Returns:
            List of document IDs
        """
        pass
    
    @abstractmethod
    def similarity_search(
        self, 
        query: str, 
        k: int = 5, 
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents.
        
        Args:
            query: Query text
            k: Number of results to return
            filter: Optional metadata filter
            **kwargs: Additional search parameters
            
        Returns:
            List of similar documents
        """
        pass
    
    @abstractmethod
    def delete(self, document_ids: List[str], **kwargs) -> None:
        """
        Delete documents from the vector store.
        
        Args:
            document_ids: List of document IDs to delete
            **kwargs: Additional parameters
        """
        pass
    
    @abstractmethod
    def get_by_id(self, document_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a document by ID.
        
        Args:
            document_id: Document ID
            
        Returns:
            Document if found, None otherwise
        """
        pass
    
    @abstractmethod
    def update(self, document_id: str, document: Dict[str, Any], **kwargs) -> None:
        """
        Update a document in the vector store.
        
        Args:
            document_id: Document ID to update
            document: Updated document
            **kwargs: Additional parameters
        """
        pass


class DocumentVectorStore(VectorStore):
    """Interface for vector-based document storage."""
    
    def add_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[str]:
        """Add documents to the vector store."""
        raise NotImplementedError
    
    def similarity_search(
        self, 
        query: str, 
        k: int = 5, 
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Search for similar documents."""
        raise NotImplementedError
    
    def delete(self, document_ids: List[str], **kwargs) -> None:
        """Delete documents from the vector store."""
        raise NotImplementedError
    
    def get_by_id(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get a document by ID."""
        raise NotImplementedError
    
    def update(self, document_id: str, document: Dict[str, Any], **kwargs) -> None:
        """Update a document in the vector store."""
        raise NotImplementedError
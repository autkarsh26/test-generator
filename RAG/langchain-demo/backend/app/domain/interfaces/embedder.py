"""Embedder interface for text embeddings."""

from abc import ABC, abstractmethod
from typing import List, Optional


class Embedder(ABC):
    """Abstract base class for text embedders."""

    @abstractmethod
    def embed_text(self, text: str, **kwargs) -> List[float]:
        pass

    @abstractmethod
    def embed_texts(self, texts: List[str], **kwargs) -> List[List[float]]:
        pass

    @abstractmethod
    def embed_query(self, text: str, **kwargs) -> List[float]:
        """
        Embed query text for retrieval.
        """
        pass

    @abstractmethod
    def get_embedding_dimension(self) -> int:
        pass


class TextEmbedder(Embedder):
    """Interface for generating text embeddings."""
    
    def embed_text(self, text: str, **kwargs) -> List[float]:
        """Embed a single text."""
        raise NotImplementedError
    
    def embed_texts(self, texts: List[str], **kwargs) -> List[List[float]]:
        """Embed multiple texts."""
        raise NotImplementedError
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of the embedding vectors."""
        raise NotImplementedError
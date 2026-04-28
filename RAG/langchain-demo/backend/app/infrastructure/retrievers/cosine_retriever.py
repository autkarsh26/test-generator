"""Cosine retriever."""

from typing import List, Dict, Any, Optional

from app.domain.interfaces.retriever import Retriever
from app.domain.interfaces.vector_store import VectorStore
from app.domain.interfaces.embedder import Embedder


class CosineRetriever(Retriever):
    """Retriever using cosine similarity."""
    
    def __init__(self, vector_store: VectorStore, embedder: Embedder):
        self.vector_store = vector_store
        self.embedder = embedder
    
    def retrieve(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant documents."""
        query_embedding = self.embedder.embed_text(query)
        return self.vector_store.similarity_search(
            query,
            k,
            filter,
            query_embedding=query_embedding
        )
    
    def retrieve_with_scores(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[tuple[Dict[str, Any], float]]:
        """Retrieve relevant documents with similarity scores."""
        results = self.retrieve(query, k, filter, **kwargs)
        return [(doc, doc.get("score", 0)) for doc in results]
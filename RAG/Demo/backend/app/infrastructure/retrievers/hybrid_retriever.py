"""Hybrid retriever."""

from typing import List, Dict, Any, Optional

from app.domain.interfaces.retriever import Retriever
from app.domain.interfaces.vector_store import VectorStore
from app.domain.interfaces.embedder import Embedder


class HybridRetriever(Retriever):
    """Retriever combining semantic and keyword search."""
    
    def __init__(
        self,
        vector_store: VectorStore,
        embedder: Embedder,
        semantic_weight: float = 0.7,
        keyword_weight: float = 0.3
    ):
        self.vector_store = vector_store
        self.embedder = embedder
        self.semantic_weight = semantic_weight
        self.keyword_weight = keyword_weight
    
    def retrieve(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant documents using hybrid search."""
        # Get semantic results
        query_embedding = self.embedder.embed_text(query)
        semantic_results = self.vector_store.similarity_search(
            query,
            k * 2,  # Get more results for re-ranking
            filter,
            query_embedding=query_embedding
        )
        
        # For now, just return semantic results
        # TODO: Implement keyword search and combine scores
        return semantic_results[:k]
    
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
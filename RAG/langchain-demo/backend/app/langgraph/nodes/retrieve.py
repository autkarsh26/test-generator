"""Retrieve Node - Get Swagger chunks from vector store"""

from typing import List, Dict, Any
from langchain_core.outputs import LLMResult

from app.infrastructure.embeddings.minilm_embedder import MiniLMEmbedder
from app.infrastructure.vectorstores.chroma_store import ChromaVectorStore


class RetrieveNode:
    """Node responsible for retrieving relevant Swagger documentation"""
    
    def __init__(self):
        self.embedder = MiniLMEmbedder()
        self.store = ChromaVectorStore(collection_name="documents")
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute retrieval based on user query"""
        
        user_query = state.get("user_query", "")
        retrieval_attempts = state.get("retrieval_attempts", 0)
        
        # Limit retrieval attempts to prevent infinite loops
        if retrieval_attempts >= 3:
            return {
                "retrieved_context": [],
                "error_message": "Max retrieval attempts reached"
            }
        
        try:
            # Generate embedding for the query
            query_vector = self.embedder.embed_text(user_query)
            
            # Search vector store
            results = self.store.similarity_search_by_vector(
                embedding=query_vector,
                k=10  # Retrieve more documents for grading
            )
            
            # Format retrieved context
            retrieved_context = []
            for i, result in enumerate(results):
                retrieved_context.append({
                    "content": result.get("content", ""),
                    "metadata": result.get("metadata", {}),
                    "score": 1.0 - (i * 0.1)  # Approximate score based on position
                })
            
            return {
                "retrieved_context": retrieved_context,
                "retrieval_attempts": retrieval_attempts + 1
            }
            
        except Exception as e:
            return {
                "retrieved_context": [],
                "error_message": f"Retrieval error: {str(e)}"
            }


# Singleton instance
retrieve_node = RetrieveNode()
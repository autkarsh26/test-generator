"""Pinecone vector store."""

from typing import List, Dict, Any, Optional
from pinecone import Pinecone

from app.domain.interfaces.vector_store import VectorStore
from app.config.secrets import secrets


class PineconeVectorStore(VectorStore):
    """Vector store using Pinecone."""
    
    def __init__(
        self,
        index_name: str = "api-qa-copilot",
        dimension: int = 1536,
        metric: str = "cosine"
    ):
        self.index_name = index_name
        self.dimension = dimension
        
        if not secrets.pinecone_api_key:
            raise ValueError("Pinecone API key not configured")
        
        self.client = Pinecone(api_key=secrets.pinecone_api_key)
        
        # Get or create index
        if index_name not in [i.name for i in self.client.list_indexes()]:
            self.client.create_index(
                name=index_name,
                dimension=dimension,
                metric=metric,
                spec={
                    "serverless": {
                        "cloud": "aws",
                        "region": "us-west-2"
                    }
                }
            )
        
        self.index = self.client.Index(index_name)
    
    def add_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[str]:
        """Add documents to the vector store."""
        vectors = []
        ids = []
        
        for i, doc in enumerate(documents):
            doc_id = doc.get("id", f"doc_{i}")
            ids.append(doc_id)
            
            vector = {
                "id": doc_id,
                "values": doc.get("embedding", []),
                "metadata": {
                    "content": doc.get("content", "")[:10000],  # Pinecone limit
                    **{k: v for k, v in doc.get("metadata", {}).items() if isinstance(v, (str, int, float, bool))}
                }
            }
            vectors.append(vector)
        
        # Upsert in batches
        batch_size = 100
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            self.index.upsert(vectors=batch)
        
        return ids
    
    def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Search for similar documents."""
        # Note: This requires query embedding - should be passed in kwargs
        query_embedding = kwargs.get("query_embedding")
        
        if query_embedding is None:
            raise ValueError("query_embedding is required for Pinecone search")
        
        results = self.index.query(
            vector=query_embedding,
            top_k=k,
            filter=filter,
            include_metadata=True,
            include_values=False
        )
        
        documents = []
        for match in results.matches:
            documents.append({
                "id": match.id,
                "content": match.metadata.get("content", ""),
                "metadata": {k: v for k, v in match.metadata.items() if k != "content"},
                "score": match.score
            })
        
        return documents
    
    def delete(self, document_ids: List[str], **kwargs) -> None:
        """Delete documents from the vector store."""
        self.index.delete(ids=document_ids)
    
    def get_by_id(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get a document by ID."""
        results = self.index.fetch(ids=[document_id])
        
        if document_id in results.vectors:
            vector = results.vectors[document_id]
            return {
                "id": document_id,
                "content": vector.metadata.get("content", ""),
                "metadata": {k: v for k, v in vector.metadata.items() if k != "content"}
            }
        
        return None
    
    def update(self, document_id: str, document: Dict[str, Any], **kwargs) -> None:
        """Update a document in the vector store."""
        # Pinecone doesn't support update, so we upsert
        self.add_documents([{**document, "id": document_id}])
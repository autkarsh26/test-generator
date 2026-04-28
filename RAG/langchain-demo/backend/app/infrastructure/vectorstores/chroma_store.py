"""Chroma vector store."""

from typing import List, Dict, Any, Optional
import chromadb

from app.domain.interfaces.vector_store import VectorStore
from app.config.settings import settings

class ChromaVectorStore(VectorStore):
    """Vector store using ChromaDB."""
    
    def __init__(
        self,
        collection_name: str = "documents",
        persist_directory: str = None
    ):
        self.persist_directory = (
            persist_directory or settings.chroma_persist_directory
        )

        self.collection_name = collection_name

        # Persistent local DB
        self.client = chromadb.PersistentClient(
            path=self.persist_directory
        )

        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def add_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[str]:
        """Add documents to the vector store."""
        ids = []
        embeddings = []
        metadatas = []
        documents_text = []
        
        for i, doc in enumerate(documents):
            doc_id = doc.get("id", f"doc_{i}")
            ids.append(doc_id)
            
            # Get embedding if provided
            embedding = doc.get("embedding")
            if embedding is not None:
                embeddings.append(embedding)
            
            # Get metadata
            metadata = doc.get("metadata", {})
            metadata["source_type"] = doc.get("source_type", "text")
            metadatas.append(metadata)
            
            # Get content
            documents_text.append(doc.get("content", ""))
        
        self.collection.add(
            ids=ids,
            embeddings=embeddings if embeddings else None,
            metadatas=metadatas,
            documents=documents_text
        )
        
        return ids
    
    def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Search for similar documents."""
        results = self.collection.query(
            query_texts=[query],
            n_results=k,
            where=filter,
            include=["documents", "metadatas", "distances"]
        )
        
        documents = []
        if results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                documents.append({
                    "id": results["ids"][0][i],
                    "content": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "score": 1 - results["distances"][0][i] if results["distances"] else 0
                })
        
        return documents
    
    def similarity_search_by_vector(
        self,
        query_embedding: List[float],
        k: int = 5,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            where=filter,
            include=["documents", "metadatas", "distances"]
        )

        documents = []

        if results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                documents.append({
                    "id": results["ids"][0][i],
                    "content": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "score": 1 - results["distances"][0][i] if results["distances"] else 0
                })

        return documents   

    def delete(self, document_ids: List[str], **kwargs) -> None:
        """Delete documents from the vector store."""
        self.collection.delete(ids=document_ids)
    
    def get_by_id(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get a document by ID."""
        try:
            result = self.collection.get(ids=[document_id])
            
            if result["documents"]:
                return {
                    "id": document_id,
                    "content": result["documents"][0],
                    "metadata": result["metadatas"][0] if result["metadatas"] else {}
                }
        except Exception:
            pass
        
        return None
    
    def update(self, document_id: str, document: Dict[str, Any], **kwargs) -> None:
        """Update a document in the vector store."""
        # ChromaDB doesn't support direct update, so we need to delete and re-add
        self.delete([document_id])
        self.add_documents([document])
    
    def count(self):
        return self.collection.count()
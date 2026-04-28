"""FAISS vector store."""

from typing import List, Dict, Any, Optional
import numpy as np
import pickle
from pathlib import Path

from app.domain.interfaces.vector_store import VectorStore


class FAISSVectorStore(VectorStore):
    """Vector store using FAISS."""
    
    def __init__(self, dimension: int = 768, index_path: str = None):
        self.dimension = dimension
        self.index_path = index_path or "faiss_index"
        self.index = None
        self.documents = {}
        self.id_to_idx = {}
        self.idx_to_id = {}
        
        # Try to load existing index
        self._load_index()
    
    def _load_index(self):
        """Load existing index if available."""
        index_file = Path(f"{self.index_path}.index")
        docs_file = Path(f"{self.index_path}.docs")
        
        if index_file.exists() and docs_file.exists():
            try:
                import faiss
                self.index = faiss.read_index(str(index_file))
                with open(docs_file, 'rb') as f:
                    data = pickle.load(f)
                    self.documents = data.get("documents", {})
                    self.id_to_idx = data.get("id_to_idx", {})
                    self.idx_to_id = data.get("idx_to_id", {})
            except Exception:
                pass
    
    def _save_index(self):
        """Save index to disk."""
        if self.index is not None:
            import faiss
            Path(self.index_path).parent.mkdir(parents=True, exist_ok=True)
            faiss.write_index(self.index, f"{self.index_path}.index")
            
            with open(f"{self.index_path}.docs", 'wb') as f:
                pickle.dump({
                    "documents": self.documents,
                    "id_to_idx": self.id_to_idx,
                    "idx_to_id": self.idx_to_id
                }, f)
    
    def add_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[str]:
        """Add documents to the vector store."""
        try:
            import faiss
        except ImportError:
            raise ImportError("faiss-cpu or faiss-gpu is required")
        
        # Initialize index if needed
        if self.index is None:
            self.index = faiss.IndexFlatIP(self.dimension)
        
        ids = []
        embeddings = []
        
        for doc in documents:
            doc_id = doc.get("id", f"doc_{len(self.documents)}")
            ids.append(doc_id)
            
            self.documents[doc_id] = {
                "content": doc.get("content", ""),
                "metadata": doc.get("metadata", {})
            }
            
            embedding = doc.get("embedding")
            if embedding:
                # Normalize for cosine similarity
                embedding = np.array(embedding, dtype=np.float32)
                embedding = embedding / np.linalg.norm(embedding)
                embeddings.append(embedding)
                
                idx = self.index.ntotal
                self.id_to_idx[doc_id] = idx
                self.idx_to_id[idx] = doc_id
        
        if embeddings:
            self.index.add(np.array(embeddings))
            self._save_index()
        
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
            raise ValueError("query_embedding is required for FAISS search")
        
        import faiss
        query_vec = np.array([query_embedding], dtype=np.float32)
        query_vec = query_vec / np.linalg.norm(query_vec)
        
        distances, indices = self.index.search(query_vec, k)
        
        documents = []
        for i, idx in enumerate(indices[0]):
            if idx >= 0:
                doc_id = self.idx_to_id.get(idx)
                if doc_id and doc_id in self.documents:
                    doc = self.documents[doc_id]
                    documents.append({
                        "id": doc_id,
                        "content": doc["content"],
                        "metadata": doc["metadata"],
                        "score": float(distances[0][i])
                    })
        
        return documents
    
    def delete(self, document_ids: List[str], **kwargs) -> None:
        """Delete documents from the vector store."""
        # FAISS doesn't support deletion, so we mark them as deleted
        for doc_id in document_ids:
            if doc_id in self.documents:
                self.documents[doc_id]["deleted"] = True
        
        self._save_index()
    
    def get_by_id(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get a document by ID."""
        doc = self.documents.get(document_id)
        if doc and not doc.get("deleted"):
            return {
                "id": document_id,
                "content": doc["content"],
                "metadata": doc["metadata"]
            }
        return None
    
    def update(self, document_id: str, document: Dict[str, Any], **kwargs) -> None:
        """Update a document in the vector store."""
        if document_id in self.documents:
            self.documents[document_id].update(document)
            self._save_index()
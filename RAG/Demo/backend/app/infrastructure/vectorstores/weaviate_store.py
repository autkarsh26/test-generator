"""Weaviate vector store."""

from typing import List, Dict, Any, Optional
import weaviate
from weaviate import WeaviateClient

from app.domain.interfaces.vector_store import VectorStore
from app.config.secrets import secrets


class WeaviateVectorStore(VectorStore):
    """Vector store using Weaviate."""
    
    def __init__(
        self,
        url: str = "http://localhost:8080",
        class_name: str = "Document"
    ):
        self.url = url
        self.class_name = class_name
        
        auth_config = None
        if secrets.weaviate_api_key:
            auth_config = weaviate.AuthApiKey(api_key=secrets.weaviate_api_key)
        
        self.client = WeaviateClient(
            url=url,
            auth_client_secret=auth_config
        )
        
        # Create schema if not exists
        self._create_schema()
    
    def _create_schema(self):
        """Create Weaviate class schema."""
        schema = {
            "class": self.class_name,
            "vectorizer": "text2vec-transformers",
            "moduleConfig": {
                "text2vec-transformers": {
                    "vectorizeClassName": False
                }
            },
            "properties": [
                {"name": "content", "dataType": ["text"]},
                {"name": "title", "dataType": ["text"]},
                {"name": "source_type", "dataType": ["text"]},
                {"name": "metadata", "dataType": ["object"]}
            ]
        }
        
        # Check if class exists
        schema_list = self.client.schema.get()
        class_exists = any(c.get("class") == self.class_name for c in schema_list.get("classes", []))
        
        if not class_exists:
            self.client.schema.create_class(schema)
    
    def add_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[str]:
        """Add documents to the vector store."""
        objects = []
        
        for i, doc in enumerate(documents):
            doc_id = doc.get("id", f"doc_{i}")
            
            obj = {
                "class": self.class_name,
                "id": doc_id,
                "vector": doc.get("embedding"),
                "properties": {
                    "content": doc.get("content", ""),
                    "title": doc.get("title", ""),
                    "source_type": doc.get("source_type", "text"),
                    "metadata": doc.get("metadata", {})
                }
            }
            objects.append(obj)
        
        # Batch insert
        with self.client.batch as batch:
            batch.add_objects(objects)
        
        return [obj["id"] for obj in objects]
    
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
            raise ValueError("query_embedding is required for Weaviate search")
        
        response = self.client.query.get(
            self.class_name,
            ["content", "title", "source_type", "metadata"]
        ).with_near_vector(
            {"vector": query_embedding}
        ).with_limit(k).do()
        
        documents = []
        for result in response["data"]["Get"][self.class_name]:
            documents.append({
                "id": result.get("_additional", {}).get("id"),
                "content": result.get("content", ""),
                "metadata": result.get("metadata", {}),
                "score": result.get("_additional", {}).get("certainty", 0)
            })
        
        return documents
    
    def delete(self, document_ids: List[str], **kwargs) -> None:
        """Delete documents from the vector store."""
        for doc_id in document_ids:
            self.client.data_object.delete(
                uuid=doc_id,
                class_name=self.class_name
            )
    
    def get_by_id(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get a document by ID."""
        try:
            result = self.client.data_object.get_by_id(
                uuid=document_id,
                class_name=self.class_name
            )
            
            if result:
                return {
                    "id": document_id,
                    "content": result.get("content", ""),
                    "metadata": result.get("metadata", {})
                }
        except Exception:
            pass
        
        return None
    
    def update(self, document_id: str, document: Dict[str, Any], **kwargs) -> None:
        """Update a document in the vector store."""
        self.client.data_object.update(
            uuid=document_id,
            class_name=self.class_name,
            data_object={
                "content": document.get("content", ""),
                "title": document.get("title", ""),
                "metadata": document.get("metadata", {})
            }
        )
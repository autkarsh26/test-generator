"""Reindex worker for rebuilding the vector store."""

import asyncio
from typing import List, Dict, Any

from app.domain.services.ingestion_service import IngestionService
from app.infrastructure.vectorstores.chroma_store import ChromaVectorStore
from app.infrastructure.embeddings.openai_embedder import OpenAIEmbedder


class ReindexWorker:
    """Worker for reindexing all documents."""
    
    def __init__(self):
        self.ingestion_service = IngestionService()
        self.vector_store = ChromaVectorStore()
        self.embedder = OpenAIEmbedder()
    
    async def reindex(self, source_paths: List[str]) -> Dict[str, Any]:
        """
        Reindex all documents from the given sources.
        
        Args:
            source_paths: List of source paths to reindex
            
        Returns:
            Reindexing results
        """
        results = {
            "total": len(source_paths),
            "success": 0,
            "failed": 0,
            "errors": []
        }
        
        for path in source_paths:
            try:
                # Ingest document
                doc = await self.ingestion_service.ingest_document(
                    path,
                    source_type="txt"
                )
                
                # Generate embedding
                embedding = self.embedder.embed_text(doc["content"])
                doc["embedding"] = embedding
                
                # Add to vector store
                self.vector_store.add_documents([doc])
                
                results["success"] += 1
                
            except Exception as e:
                results["failed"] += 1
                results["errors"].append({
                    "path": path,
                    "error": str(e)
                })
        
        return results
    
    async def reindex_all(self) -> Dict[str, Any]:
        """Reindex all documents in the vector store."""
        # TODO: Get all document paths from database
        return await self.reindex([])
    
    async def clear_index(self) -> bool:
        """Clear the entire vector store."""
        # TODO: Implement clearing the index
        return True
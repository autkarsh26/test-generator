"""Sync worker for synchronizing data from external sources."""

import asyncio
from typing import Dict, Any, List

from app.domain.services.ingestion_service import IngestionService
from app.infrastructure.loaders.swagger_loader import SwaggerLoader
from app.infrastructure.loaders.confluence_loader import ConfluenceLoader
from app.infrastructure.loaders.jira_loader import JiraLoader


class SyncWorker:
    """Worker for syncing data from external sources."""
    
    def __init__(self):
        self.ingestion_service = IngestionService()
        self.loaders = {
            "swagger": SwaggerLoader(),
            "confluence": ConfluenceLoader(),
            "jira": JiraLoader()
        }
    
    async def sync_source(self, source_id: str, source_type: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sync data from a single source.
        
        Args:
            source_id: Source identifier
            source_type: Type of source (swagger, confluence, jira)
            config: Source configuration
            
        Returns:
            Sync results
        """
        results = {
            "source_id": source_id,
            "source_type": source_type,
            "total": 0,
            "success": 0,
            "failed": 0,
            "errors": []
        }
        
        loader = self.loaders.get(source_type)
        if not loader:
            results["errors"].append(f"Unknown source type: {source_type}")
            return results
        
        try:
            # Load documents
            documents = loader.load(config.get("path", ""))
            
            results["total"] = len(documents)
            
            # Ingest each document
            for doc in documents:
                try:
                    await self.ingestion_service.ingest_document(
                        doc["content"],
                        source_type
                    )
                    results["success"] += 1
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append(str(e))
        
        except Exception as e:
            results["errors"].append(str(e))
        
        return results
    
    async def sync_all(self, sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Sync data from all configured sources.
        
        Args:
            sources: List of source configurations
            
        Returns:
            List of sync results
        """
        results = []
        
        for source in sources:
            result = await self.sync_source(
                source.get("id"),
                source.get("type"),
                source.get("config", {})
            )
            results.append(result)
        
        return results
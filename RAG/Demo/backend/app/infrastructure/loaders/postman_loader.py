"""Postman loader."""

from typing import List, Dict, Any, Optional
import json
from pathlib import Path

from app.domain.interfaces.loader import Loader


class PostmanLoader(Loader):
    """Loader for Postman collections."""
    
    def __init__(self):
        self.supported_extensions = [".json"]
    
    def load(self, source_path: str, **kwargs) -> List[Dict[str, Any]]:
        """Load Postman collection."""
        path = Path(source_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {source_path}")
        
        with open(path, 'r', encoding='utf-8') as f:
            collection = json.load(f)
        
        documents = self._extract_items(collection)
        
        return documents
    
    def validate_source(self, source_path: str) -> bool:
        """Validate if the source is accessible."""
        path = Path(source_path)
        return path.exists() and path.suffix in self.supported_extensions
    
    def get_supported_types(self) -> List[str]:
        """Get list of supported file types."""
        return self.supported_extensions
    
    def _extract_items(self, collection: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract items from Postman collection."""
        documents = []
        
        info = collection.get("info", {})
        name = info.get("name", "Collection")
        
        items = collection.get("item", [])
        
        for item in self._flatten_items(items):
            if "request" in item:
                request = item["request"]
                
                doc = {
                    "title": item.get("name", ""),
                    "content": self._format_request(request),
                    "source_type": "postman",
                    "metadata": {
                        "collection": name,
                        "method": request.get("method", "GET"),
                        "url": request.get("url", {}),
                        "header": request.get("header", []),
                        "body": request.get("body", {})
                    }
                }
                documents.append(doc)
        
        return documents
    
    def _flatten_items(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Flatten nested items."""
        result = []
        
        for item in items:
            if "item" in item:
                result.extend(self._flatten_items(item["item"]))
            else:
                result.append(item)
        
        return result
    
    def _format_request(self, request: Dict[str, Any]) -> str:
        """Format request details as text."""
        url = request.get("url", {})
        url_str = url.get("raw", "") if isinstance(url, dict) else str(url)
        
        lines = [
            f"Method: {request.get('method', 'GET')}",
            f"URL: {url_str}",
        ]
        
        headers = request.get("header", [])
        if headers:
            lines.append("\nHeaders:")
            for header in headers:
                lines.append(f"  - {header.get('key')}: {header.get('value')}")
        
        body = request.get("body", {})
        if body:
            lines.append(f"\nBody: {json.dumps(body, indent=2)}")
        
        return "\n".join(lines)
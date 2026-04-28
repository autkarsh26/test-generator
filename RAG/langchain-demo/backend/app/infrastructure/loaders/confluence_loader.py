"""Confluence loader."""

from typing import List, Dict, Any, Optional
import requests

from app.domain.interfaces.loader import Loader


class ConfluenceLoader(Loader):
    """Loader for Confluence pages."""
    
    def __init__(self, base_url: Optional[str] = None, api_token: Optional[str] = None):
        self.base_url = base_url
        self.api_token = api_token
    
    def load(self, source_path: str, **kwargs) -> List[Dict[str, Any]]:
        """Load pages from Confluence."""
        space_key = kwargs.get("space_key", "")
        max_results = kwargs.get("max_results", 50)
        
        if not self.base_url:
            raise ValueError("Confluence base URL not configured")
        
        # Placeholder for actual implementation
        documents = []
        
        # This would be actual API call in production:
        # response = requests.get(
        #     f"{self.base_url}/wiki/api/v2/pages",
        #     params={"spaceId": space_key, "limit": max_results},
        #     headers={"Authorization": f"Bearer {self.api_token}"}
        # )
        
        return documents
    
    def validate_source(self, source_path: str) -> bool:
        """Validate if the source is accessible."""
        if not self.base_url:
            return False
        
        try:
            response = requests.get(
                f"{self.base_url}/wiki/api/v2",
                headers={"Authorization": f"Bearer {self.api_token}"},
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False
    
    def get_supported_types(self) -> List[str]:
        """Get list of supported types."""
        return ["confluence"]
    
    def _extract_page(self, page: Dict[str, Any]) -> Dict[str, Any]:
        """Extract page content."""
        return {
            "title": page.get("title", ""),
            "content": page.get("body", {}).get("storage", {}).get("value", ""),
            "source_type": "confluence",
            "metadata": {
                "page_id": page.get("id"),
                "space_key": page.get("spaceId"),
                "created_at": page.get("createdAt"),
                "updated_at": page.get("version", {}).get("createdAt")
            }
        }
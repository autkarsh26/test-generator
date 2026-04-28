"""Jira loader."""

from typing import List, Dict, Any, Optional
import requests

from app.domain.interfaces.loader import Loader


class JiraLoader(Loader):
    """Loader for Jira issues."""
    
    def __init__(self, base_url: Optional[str] = None, api_token: Optional[str] = None):
        self.base_url = base_url
        self.api_token = api_token
        self.default_fields = ["summary", "description", "issuetype", "status", "created"]
    
    def load(self, source_path: str, **kwargs) -> List[Dict[str, Any]]:
        """Load issues from Jira."""
        # TODO: Implement actual Jira API integration
        jql = kwargs.get("jql", "project = API")
        max_results = kwargs.get("max_results", 50)
        
        if not self.base_url:
            raise ValueError("Jira base URL not configured")
        
        # Placeholder for actual implementation
        documents = []
        
        # This would be actual API call in production:
        # response = requests.get(
        #     f"{self.base_url}/rest/api/3/search",
        #     params={"jql": jql, "maxResults": max_results},
        #     headers={"Authorization": f"Bearer {self.api_token}"}
        # )
        
        return documents
    
    def validate_source(self, source_path: str) -> bool:
        """Validate if the source is accessible."""
        if not self.base_url:
            return False
        
        try:
            response = requests.get(
                f"{self.base_url}/rest/api/3/myself",
                headers={"Authorization": f"Bearer {self.api_token}"},
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False
    
    def get_supported_types(self) -> List[str]:
        """Get list of supported types."""
        return ["jira"]
    
    def _extract_issue(self, issue: Dict[str, Any]) -> Dict[str, Any]:
        """Extract issue fields."""
        fields = issue.get("fields", {})
        
        return {
            "title": fields.get("summary", ""),
            "content": f"{fields.get('summary', '')}\n\n{fields.get('description', '')}",
            "source_type": "jira",
            "metadata": {
                "issue_key": issue.get("key"),
                "issue_type": fields.get("issuetype", {}).get("name"),
                "status": fields.get("status", {}).get("name"),
                "created": fields.get("created"),
                "updated": fields.get("updated")
            }
        }
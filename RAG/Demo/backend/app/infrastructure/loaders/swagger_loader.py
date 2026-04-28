"""Swagger/OpenAPI loader."""
import requests
from urllib.parse import urlparse
from typing import List, Dict, Any, Optional
import json
import yaml
from pathlib import Path

from app.domain.interfaces.loader import Loader


class SwaggerLoader(Loader):
    """Loader for Swagger/OpenAPI specifications."""
    
    def __init__(self):
        self.supported_extensions = [".json", ".yaml", ".yml"]

    def _is_url(self, source_path: str) -> bool:
        parsed = urlparse(source_path)
        return parsed.scheme in ("http", "https")
    
    def load(self, source_path: str, **kwargs) -> List[Dict[str, Any]]:
        """Load Swagger/OpenAPI from file OR URL"""

        # URL case
        if self._is_url(source_path):

            response = requests.get(source_path, timeout=20)
            response.raise_for_status()

            content_type = response.headers.get("content-type", "").lower()

            if "yaml" in content_type or source_path.endswith((".yaml", ".yml")):
                spec = yaml.safe_load(response.text)
            else:
                spec = response.json()

            return self._extract_endpoints(spec)

        # Local file case
        else:
            path = Path(source_path)

            if not path.exists():
                raise FileNotFoundError(f"File not found: {source_path}")

            with open(path, "r", encoding="utf-8") as f:
                if path.suffix in [".yaml", ".yml"]:
                    spec = yaml.safe_load(f)
                else:
                    spec = json.load(f)

            return self._extract_endpoints(spec)
    
    def validate_source(self, source_path: str) -> bool:
        if self._is_url(source_path):
            return True

        path = Path(source_path)

        return path.exists() and path.suffix in self.supported_extensions
    
    def get_supported_types(self) -> List[str]:
        """Get list of supported file types."""
        return self.supported_extensions
    
    def _extract_endpoints(self, spec: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract endpoints from OpenAPI specification."""
        documents = []
        
        
        info = spec.get("info", {})
        title = info.get("title", "API")
        version = info.get("version", "1.0.0")
        
        paths = spec.get("paths", {})
        
        for path, methods in paths.items():
            for method, details in methods.items():
                if method.upper() in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                    doc = {
                        "id": f"{method}_{path}".replace("/", "_").replace("{", "").replace("}", ""),
                        "title": f"{method.upper()} {path}",
                        "content": self._format_endpoint(path, method, details),
                        "source_type": "swagger",
                        "metadata": {
                            "api_title": title,
                            "api_version": version,
                            "endpoint": path,
                            "method": method.upper(),
                            "summary": details.get("summary", ""),
                            "description": details.get("description", ""),
                            "tags": details.get("tags", []),
                            "parameters": details.get("parameters", []),
                            "request_body": details.get("requestBody", {}),
                            "responses": details.get("responses", {})
                        }
                    }
                    documents.append(doc)
        
        return documents
    
    def _format_endpoint(self, path: str, method: str, details: Dict[str, Any]) -> str:
        """Format endpoint details as text."""
        lines = [
            f"Endpoint: {method.upper()} {path}",
            f"Summary: {details.get('summary', 'N/A')}",
            f"Description: {details.get('description', 'N/A')}",
        ]
        
        params = details.get("parameters", [])
        if params:
            lines.append("\nParameters:")
            for param in params:
                lines.append(f"  - {param.get('name')} ({param.get('in', 'unknown')}): {param.get('description', 'N/A')}")
        
        request_body = details.get("requestBody", {})
        if request_body:
            lines.append(f"\nRequest Body: {json.dumps(request_body, indent=2)}")
        
        responses = details.get("responses", {})
        if responses:
            lines.append("\nResponses:")
            for status, response in responses.items():
                lines.append(f"  - {status}: {response.get('description', 'N/A')}")
        
        return "\n".join(lines)
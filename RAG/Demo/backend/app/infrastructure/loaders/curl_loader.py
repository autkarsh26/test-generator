"""cURL loader."""

from typing import List, Dict, Any, Optional
import re
from pathlib import Path

from app.domain.interfaces.loader import Loader


class CurlLoader(Loader):
    """Loader for cURL commands."""
    
    def __init__(self):
        self.supported_extensions = [".sh", ".txt"]
    
    def load(self, source_path: str, **kwargs) -> List[Dict[str, Any]]:
        """Load cURL commands from file."""
        path = Path(source_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {source_path}")
        
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        documents = self._extract_curl_commands(content)
        
        return documents
    
    def validate_source(self, source_path: str) -> bool:
        """Validate if the source is accessible."""
        path = Path(source_path)
        return path.exists() and path.suffix in self.supported_extensions
    
    def get_supported_types(self) -> List[str]:
        """Get list of supported file types."""
        return self.supported_extensions
    
    def _extract_curl_commands(self, content: str) -> List[Dict[str, Any]]:
        """Extract cURL commands from content."""
        documents = []
        
        # Pattern to match curl commands
        pattern = r'(curl\s+[^\n]+)'
        matches = re.findall(pattern, content, re.MULTILINE)
        
        for i, curl_cmd in enumerate(matches):
            parsed = self._parse_curl(curl_cmd)
            
            if parsed:
                doc = {
                    "title": f"cURL Command {i+1}",
                    "content": curl_cmd,
                    "source_type": "curl",
                    "metadata": parsed
                }
                documents.append(doc)
        
        return documents
    
    def _parse_curl(self, curl_cmd: str) -> Dict[str, Any]:
        """Parse cURL command."""
        result = {
            "method": "GET",
            "url": "",
            "headers": {},
            "data": None
        }
        
        # Extract URL
        url_match = re.search(r'curl\s+(?:-X\s+\w+\s+)?([^\s]+)', curl_cmd)
        if url_match:
            result["url"] = url_match.group(1)
        
        # Extract method
        method_match = re.search(r'-X\s+(\w+)', curl_cmd)
        if method_match:
            result["method"] = method_match.group(1)
        
        # Extract headers
        header_matches = re.findall(r'-H\s+[\'"]([^\'"]+)[\'"]', curl_cmd)
        for header in header_matches:
            if ":" in header:
                key, value = header.split(":", 1)
                result["headers"][key.strip()] = value.strip()
        
        # Extract data
        data_match = re.search(r'-d\s+[\'"]([^\'"]+)[\'"]', curl_cmd)
        if data_match:
            result["data"] = data_match.group(1)
        
        return result
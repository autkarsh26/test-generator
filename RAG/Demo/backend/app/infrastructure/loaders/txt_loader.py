"""Text file loader."""

from typing import List, Dict, Any, Optional
from pathlib import Path

from app.domain.interfaces.loader import Loader


class TxtLoader(Loader):
    """Loader for text files."""
    
    def __init__(self):
        self.supported_extensions = [".txt", ".md", ".markdown"]
    
    def load(self, source_path: str, **kwargs) -> List[Dict[str, Any]]:
        """Load text file."""
        path = Path(source_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {source_path}")
        
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        documents = [{
            "title": path.stem,
            "content": content,
            "source_type": "txt",
            "metadata": {
                "file_name": path.name,
                "file_size": path.stat().st_size
            }
        }]
        
        return documents
    
    def validate_source(self, source_path: str) -> bool:
        """Validate if the source is accessible."""
        path = Path(source_path)
        return path.exists() and path.suffix.lower() in self.supported_extensions
    
    def get_supported_types(self) -> List[str]:
        """Get list of supported file types."""
        return self.supported_extensions
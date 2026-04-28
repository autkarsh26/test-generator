"""DOCX loader."""

from typing import List, Dict, Any, Optional
from pathlib import Path

from app.domain.interfaces.loader import Loader


class DocxLoader(Loader):
    """Loader for DOCX documents."""
    
    def __init__(self):
        self.supported_extensions = [".docx", ".doc"]
    
    def load(self, source_path: str, **kwargs) -> List[Dict[str, Any]]:
        """Load DOCX document."""
        path = Path(source_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {source_path}")
        
        # TODO: Implement actual DOCX parsing
        # This would use python-docx library
        
        documents = [{
            "title": path.stem,
            "content": f"DOCX content from {source_path}",
            "source_type": "docx",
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
"""PDF loader."""

from typing import List, Dict, Any, Optional
from pathlib import Path

from app.domain.interfaces.loader import Loader


class PDFLoader(Loader):
    """Loader for PDF documents."""
    
    def __init__(self):
        self.supported_extensions = [".pdf"]
    
    def load(self, source_path: str, **kwargs) -> List[Dict[str, Any]]:
        """Load PDF document."""
        path = Path(source_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {source_path}")
        
        # TODO: Implement actual PDF parsing
        # This would use libraries like PyPDF2, pdfplumber, or pymupdf
        
        documents = [{
            "title": path.stem,
            "content": f"PDF content from {source_path}",
            "source_type": "pdf",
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
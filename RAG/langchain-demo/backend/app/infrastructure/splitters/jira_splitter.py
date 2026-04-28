"""Jira splitter."""

from typing import List, Dict, Any
import re

from app.domain.interfaces.splitter import Splitter


class JiraSplitter(Splitter):
    """Splitter for Jira content."""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def split(self, text: str, **kwargs) -> List[Dict[str, Any]]:
        """Split Jira content by issue."""
        # Split by issue key pattern
        pattern = r'[A-Z]+-\d+'
        matches = list(re.finditer(pattern, text))
        
        chunks = []
        for i, match in enumerate(matches):
            start = match.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            
            chunk_text = text[start:end].strip()
            
            if chunk_text and len(chunk_text) > 50:  # Skip very short chunks
                chunks.append({
                    "content": chunk_text,
                    "metadata": {
                        "issue_key": match.group(),
                        "chunk_index": i
                    }
                })
        
        return chunks
    
    def split_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[Dict[str, Any]]:
        """Split multiple documents."""
        all_chunks = []
        
        for doc in documents:
            content = doc.get("content", "")
            chunks = self.split(content, **kwargs)
            
            for chunk in chunks:
                chunk["metadata"]["source"] = doc.get("source_type", "jira")
                chunk["metadata"]["title"] = doc.get("title", "")
            
            all_chunks.extend(chunks)
        
        return all_chunks
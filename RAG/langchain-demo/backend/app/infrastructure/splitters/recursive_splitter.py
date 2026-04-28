"""Recursive splitter."""

from typing import List, Dict, Any

from app.domain.interfaces.splitter import Splitter


class RecursiveSplitter(Splitter):
    """Splitter that recursively tries to split text at various levels."""
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separators: List[str] = None
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or [
            "\n\n",
            "\n",
            ". ",
            ", ",
            " ",
            ""
        ]
    
    def split(self, text: str, **kwargs) -> List[Dict[str, Any]]:
        """Split text recursively."""
        chunks = self._split_text(text, self.separators)
        
        return [
            {
                "content": chunk,
                "metadata": {"chunk_index": i}
            }
            for i, chunk in enumerate(chunks)
        ]
    
    def _split_text(self, text: str, separators: List[str]) -> List[str]:
        """Recursively split text."""
        # If text is small enough, return as is
        if len(text) // 4 <= self.chunk_size:
            return [text]
        
        # Try to split at each separator level
        separator = separators[0]
        remaining_separators = separators[1:]
        
        if not separator:
            # Fall back to character-level splitting
            return self._split_by_size(text)
        
        # Split by separator
        parts = text.split(separator)
        
        # If splitting worked, try to chunk each part
        if len(parts) > 1:
            result = []
            current = ""
            
            for part in parts:
                test = current + separator + part if current else part
                
                if len(test) // 4 <= self.chunk_size:
                    current = test
                else:
                    if current:
                        if remaining_separators:
                            # Try to split further
                            sub_chunks = self._split_text(current, remaining_separators)
                            result.extend(sub_chunks)
                        else:
                            result.append(current)
                    
                    # Check if current part itself needs splitting
                    if len(part) // 4 > self.chunk_size:
                        if remaining_separators:
                            sub_chunks = self._split_text(part, remaining_separators)
                            result.extend(sub_chunks)
                        else:
                            result.append(part)
                    else:
                        current = part
            
            # Add remaining
            if current:
                if remaining_separators:
                    sub_chunks = self._split_text(current, remaining_separators)
                    result.extend(sub_chunks)
                else:
                    result.append(current)
            
            if result:
                return result
        
        # If current separator didn't work, try next one
        if remaining_separators:
            return self._split_text(text, remaining_separators)
        
        # Last resort: split by size
        return self._split_by_size(text)
    
    def _split_by_size(self, text: str) -> List[str]:
        """Split text by size when no better option exists."""
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size * 4
            chunk = text[start:end]
            chunks.append(chunk)
            start = end - self.chunk_overlap
        
        return chunks
    
    def split_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[Dict[str, Any]]:
        """Split multiple documents."""
        all_chunks = []
        
        for doc in documents:
            content = doc.get("content", "")
            chunks = self.split(content, **kwargs)
            
            for chunk in chunks:
                chunk["metadata"]["source"] = doc.get("source_type", "text")
                chunk["metadata"]["title"] = doc.get("title", "")
            
            all_chunks.extend(chunks)
        
        return all_chunks
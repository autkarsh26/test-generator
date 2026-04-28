"""Token splitter."""

from typing import List, Dict, Any

from app.domain.interfaces.splitter import Splitter


class TokenSplitter(Splitter):
    """Splitter that splits text by token count."""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def split(self, text: str, **kwargs) -> List[Dict[str, Any]]:
        """Split text by token count."""
        # Simple token estimation: 1 token ≈ 4 characters
        tokens_per_chunk = self.chunk_size
        overlap_tokens = self.chunk_overlap
        
        # Split by newlines first for better context
        lines = text.split('\n')
        
        chunks = []
        current_chunk = []
        current_tokens = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Estimate tokens
            line_tokens = len(line) // 4
            
            if current_tokens + line_tokens > tokens_per_chunk and current_chunk:
                chunks.append({
                    "content": "\n".join(current_chunk),
                    "metadata": {"chunk_index": len(chunks), "tokens": current_tokens}
                })
                
                # Keep overlap
                overlap_lines = []
                overlap_tokens_count = 0
                for l in reversed(current_chunk):
                    overlap_lines.insert(0, l)
                    overlap_tokens_count += len(l) // 4
                    if overlap_tokens_count >= overlap_tokens:
                        break
                
                current_chunk = overlap_lines
                current_tokens = overlap_tokens_count
            
            current_chunk.append(line)
            current_tokens += line_tokens
        
        # Add remaining chunk
        if current_chunk:
            chunks.append({
                "content": "\n".join(current_chunk),
                "metadata": {"chunk_index": len(chunks), "tokens": current_tokens}
            })
        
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
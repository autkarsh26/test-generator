"""Semantic splitter."""

from typing import List, Dict, Any
import re

from app.domain.interfaces.splitter import Splitter


class SemanticSplitter(Splitter):
    """Splitter that splits text based on semantic boundaries."""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def split(self, text: str, **kwargs) -> List[Dict[str, Any]]:
        """Split text based on semantic boundaries."""
        # Define semantic boundaries
        boundaries = [
            r'\n##\s+',  # H2 headers
            r'\n###\s+',  # H3 headers
            r'\n####\s+',  # H4 headers
            r'\n\n',  # Paragraphs
        ]
        
        # Build pattern
        pattern = '|'.join(boundaries)
        segments = re.split(pattern, text)
        
        chunks = []
        current_chunk = []
        current_size = 0
        
        for i, segment in enumerate(segments):
            segment = segment.strip()
            if not segment:
                continue
            
            segment_size = len(segment)
            
            # If single segment is larger than chunk_size, split it
            if segment_size > self.chunk_size:
                # Flush current chunk
                if current_chunk:
                    chunks.append({
                        "content": "\n\n".join(current_chunk),
                        "metadata": {"chunk_index": len(chunks)}
                    })
                    current_chunk = []
                    current_size = 0
                
                # Split large segment
                sub_chunks = self._split_large_segment(segment)
                chunks.extend(sub_chunks)
            else:
                # Check if adding this segment would exceed chunk size
                if current_size + segment_size > self.chunk_size and current_chunk:
                    chunks.append({
                        "content": "\n\n".join(current_chunk),
                        "metadata": {"chunk_index": len(chunks)}
                    })
                    
                    # Keep overlap
                    overlap_text = "\n\n".join(current_chunk)
                    if len(overlap_text) > self.chunk_overlap:
                        overlap_text = overlap_text[-self.chunk_overlap:]
                    current_chunk = [overlap_text]
                    current_size = len(overlap_text)
                
                current_chunk.append(segment)
                current_size += segment_size
        
        # Add remaining chunk
        if current_chunk:
            chunks.append({
                "content": "\n\n".join(current_chunk),
                "metadata": {"chunk_index": len(chunks)}
            })
        
        return chunks
    
    def _split_large_segment(self, text: str) -> List[Dict[str, Any]]:
        """Split a large segment into smaller chunks."""
        chunks = []
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        current_chunk = []
        current_size = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            sentence_size = len(sentence)
            
            if current_size + sentence_size > self.chunk_size and current_chunk:
                chunks.append({
                    "content": " ".join(current_chunk),
                    "metadata": {"chunk_index": len(chunks)}
                })
                current_chunk = []
                current_size = 0
            
            current_chunk.append(sentence)
            current_size += sentence_size
        
        if current_chunk:
            chunks.append({
                "content": " ".join(current_chunk),
                "metadata": {"chunk_index": len(chunks)}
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
"""Enhanced Swagger Cleaner - Better cleaning for accurate embeddings"""

import re
import json
from typing import List, Dict, Any, Optional


class EnhancedSwaggerCleaner:
    """
    Enhanced cleaner for Swagger/OpenAPI content.
    Focuses on extracting clean, structured data for embeddings.
    """
    
    def __init__(self):
        # Patterns to remove
        self.remove_patterns = [
            r'```[\s\S]*?```',           # Markdown code blocks
            r'<[^>]+>',                  # HTML tags
            r'\{\s*"example".*?\}',      # Inline JSON examples
            r'//[^\n]*',                 # Single-line comments
            r'/\*[\s\S]*?\*/',           # Multi-line comments
        ]
        
        # Noise patterns to normalize
        self.noise_patterns = {
            r'\s+': ' ',                  # Multiple spaces
            r'\n{3,}': '\n\n',            # Multiple newlines
            r'[ \t]+\n': '\n',           # Trailing spaces before newlines
            r'\n[ \t]+': '\n',            # Leading spaces after newlines
        }
    
    def clean(self, text: str, **kwargs) -> str:
        """Clean Swagger endpoint content for embeddings"""
        
        if not text:
            return ""
        
        # Step 1: Remove patterns
        cleaned = text
        for pattern in self.remove_patterns:
            cleaned = re.sub(pattern, '', cleaned)
        
        # Step 2: Normalize noise
        for pattern, replacement in self.noise_patterns.items():
            cleaned = re.sub(pattern, replacement, cleaned)
        
        # Step 3: Remove duplicate lines
        cleaned = self._remove_duplicates(cleaned)
        
        # Step 4: Clean up API-specific noise
        cleaned = self._clean_api_specific(cleaned)
        
        return cleaned.strip()
    
    def _remove_duplicates(self, text: str) -> str:
        """Remove duplicate lines while preserving order"""
        lines = text.split("\n")
        seen = set()
        unique_lines = []
        
        for line in lines:
            # Normalize for comparison (lowercase, stripped)
            normalized = line.strip().lower()
            if normalized and normalized not in seen:
                seen.add(normalized)
                unique_lines.append(line)
        
        return "\n".join(unique_lines)
    
    def _clean_api_specific(self, text: str) -> str:
        """Clean API-specific noise patterns"""
        lines = []
        
        for line in text.split("\n"):
            line = line.strip()
            
            # Skip empty lines
            if not line:
                continue
            
            # Skip very short lines that are likely noise
            if len(line) < 3:
                continue
            
            # Skip lines that are just special characters
            if re.match(r'^[_\-*=]+$', line):
                continue
            
            lines.append(line)
        
        return "\n".join(lines)
    
    def clean_batch(self, texts: List[str], **kwargs) -> List[str]:
        """Clean multiple texts"""
        return [self.clean(text, **kwargs) for text in texts]
    
    def clean_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and sanitize metadata for vector storage"""
        cleaned = {}
        
        for key, value in metadata.items():
            # Skip None values
            if value is None:
                continue
            
            # Skip complex objects that can't be stored
            if isinstance(value, (dict, list)):
                # Serialize complex types
                try:
                    cleaned[key] = json.dumps(value, default=str)
                except:
                    continue
            elif isinstance(value, (str, int, float, bool)):
                cleaned[key] = value
        
        return cleaned


# Singleton instance
enhanced_swagger_cleaner = EnhancedSwaggerCleaner()
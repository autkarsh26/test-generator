"""Confluence cleaner."""

from typing import List
import re

from app.domain.interfaces.cleaner import Cleaner


class ConfluenceCleaner(Cleaner):
    """Cleaner for Confluence content."""
    
    def clean(self, text: str, **kwargs) -> str:
        """Clean Confluence content."""
        # Remove Confluence-specific markup
        text = re.sub(r'\{panel:[^\}]*\}', '', text)
        text = re.sub(r'\{panel\}', '', text)
        text = re.sub(r'\{color:[^\}]*\}[^\{]*\{color\}', '', text)
        
        # Remove macros
        text = re.sub(r'\{[a-z]+:[^\}]*\}', '', text)
        
        # Remove Atlassian wiki markup
        text = re.sub(r'h[1-6]\. ', '', text)
        text = re.sub(r'\*([^*]+)\*', r'\1', text)
        text = re.sub(r'_([^_]+)_', r'\1', text)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    def clean_batch(self, texts: List[str], **kwargs) -> List[str]:
        """Clean multiple texts."""
        return [self.clean(text, **kwargs) for text in texts]
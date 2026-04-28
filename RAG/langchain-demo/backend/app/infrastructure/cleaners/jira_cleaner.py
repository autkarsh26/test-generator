"""Jira cleaner."""

from typing import List
import re

from app.domain.interfaces.cleaner import Cleaner


class JiraCleaner(Cleaner):
    """Cleaner for Jira content."""
    
    def clean(self, text: str, **kwargs) -> str:
        """Clean Jira content."""
        # Remove Jira-specific markup
        text = re.sub(r'\{code:[^\}]*\}', '', text)
        text = re.sub(r'\{code\}', '', text)
        text = re.sub(r'\{noformat\}', '', text)
        
        # Remove Atlassian document format
        text = re.sub(r'h[1-6]\. ', '', text)
        
        # Remove macros
        text = re.sub(r'\[~[^\]]+\]', '', text)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    def clean_batch(self, texts: List[str], **kwargs) -> List[str]:
        """Clean multiple texts."""
        return [self.clean(text, **kwargs) for text in texts]
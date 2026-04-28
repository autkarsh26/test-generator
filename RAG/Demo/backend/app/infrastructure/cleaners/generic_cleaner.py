"""Generic text cleaner."""

from typing import List
import re

from app.domain.interfaces.cleaner import Cleaner


class GenericCleaner(Cleaner):
    """Generic text cleaner for common cleaning tasks."""
    
    def clean(self, text: str, **kwargs) -> str:
        """Clean text content."""
        # Remove URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # Remove email addresses
        text = re.sub(r'\S+@\S+\.\S+', '', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove excessive newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def clean_batch(self, texts: List[str], **kwargs) -> List[str]:
        """Clean multiple texts."""
        return [self.clean(text, **kwargs) for text in texts]
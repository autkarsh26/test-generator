"""PII (Personally Identifiable Information) cleaner."""

from typing import List
import re

from app.domain.interfaces.cleaner import Cleaner


class PIICleaner(Cleaner):
    """Cleaner for removing PII from text."""
    
    def __init__(self):
        # Common PII patterns
        self.patterns = {
            'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
            'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'credit_card': r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',
            'ip_address': r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
        }
    
    def clean(self, text: str, **kwargs) -> str:
        """Remove PII from text."""
        mask = kwargs.get('mask', '[REDACTED]')
        enabled_types = kwargs.get('types', list(self.patterns.keys()))
        
        for pii_type in enabled_types:
            if pii_type in self.patterns:
                pattern = self.patterns[pii_type]
                text = re.sub(pattern, mask, text)
        
        return text
    
    def clean_batch(self, texts: List[str], **kwargs) -> List[str]:
        """Clean multiple texts."""
        return [self.clean(text, **kwargs) for text in texts]
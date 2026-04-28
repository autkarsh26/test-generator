"""Swagger cleaner."""

from typing import List
import re

from app.domain.interfaces.cleaner import Cleaner


class SwaggerCleaner(Cleaner):
    """Cleaner for Swagger/OpenAPI content."""
    
    def clean(self, text: str, **kwargs) -> str:
        """Clean Swagger endpoint content for embeddings"""

        # Remove markdown code blocks
        text = re.sub(r'```[\s\S]*?```', '', text)

        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)

        # Remove huge inline JSON examples (optional POC)
        text = re.sub(r'\{.*?"example".*?\}', '', text)

        # Split lines
        lines = text.split("\n")

        cleaned_lines = []
        seen = set()

        for line in lines:
            line = line.strip()

            if not line:
                continue

            # remove duplicate lines
            if line in seen:
                continue

            seen.add(line)

            cleaned_lines.append(line)

        # Rejoin
        text = "\n".join(cleaned_lines)

        # normalize spaces
        text = re.sub(r'[ \t]+', ' ', text)

        # remove too many newlines
        text = re.sub(r'\n{3,}', '\n\n', text)

        return text.strip()
    
    
    def clean_batch(self, texts: List[str], **kwargs) -> List[str]:
        """Clean multiple texts."""
        return [self.clean(text, **kwargs) for text in texts]
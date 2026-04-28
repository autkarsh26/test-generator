"""E5 embedder."""

from typing import List
import requests

from app.domain.interfaces.embedder import Embedder


class E5Embedder(Embedder):
    """Embedder using E5 (Embodied Multilingual) models."""
    
    def __init__(self, model_name: str = "intfloat/e5-base-v2", base_url: str = "http://localhost:8080"):
        self.model_name = model_name
        self.base_url = base_url
        self.dimension = 768  # Default for e5-base
    
    def embed_text(self, text: str, **kwargs) -> List[float]:
        """Embed a single text."""
        # E5 requires "query: " or "passage: " prefix
        prefix = kwargs.get("prefix", "query: ")
        text_with_prefix = prefix + text
        
        response = requests.post(
            f"{self.base_url}/embed",
            json={"texts": [text_with_prefix], "model": self.model_name},
            timeout=30
        )
        response.raise_for_status()
        return response.json()["embeddings"][0]
    
    def embed_texts(self, texts: List[str], **kwargs) -> List[List[float]]:
        """Embed multiple texts."""
        prefix = kwargs.get("prefix", "query: ")
        texts_with_prefix = [prefix + text for text in texts]
        
        response = requests.post(
            f"{self.base_url}/embed",
            json={"texts": texts_with_prefix, "model": self.model_name},
            timeout=30
        )
        response.raise_for_status()
        return response.json()["embeddings"]
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of the embedding vectors."""
        return self.dimension
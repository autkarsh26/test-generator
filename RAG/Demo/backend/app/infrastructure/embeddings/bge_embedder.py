"""BGE embedder."""

from typing import List
import requests

from app.domain.interfaces.embedder import Embedder


class BGEEmbedder(Embedder):
    """Embedder using BGE (BAAI General Embedding) models."""
    
    def __init__(self, model_name: str = "bge-base-en-v1.5", base_url: str = "http://localhost:8080"):
        self.model_name = model_name
        self.base_url = base_url
        self.dimension = 768  # Default for bge-base
    
    def embed_text(self, text: str, **kwargs) -> List[float]:
        """Embed a single text."""
        response = requests.post(
            f"{self.base_url}/embed",
            json={"texts": [text], "model": self.model_name},
            timeout=30
        )
        response.raise_for_status()
        return response.json()["embeddings"][0]
    
    def embed_texts(self, texts: List[str], **kwargs) -> List[List[float]]:
        """Embed multiple texts."""
        response = requests.post(
            f"{self.base_url}/embed",
            json={"texts": texts, "model": self.model_name},
            timeout=30
        )
        response.raise_for_status()
        return response.json()["embeddings"]
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of the embedding vectors."""
        return self.dimension
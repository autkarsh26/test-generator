"""OpenAI embedder."""

from typing import List
from openai import OpenAI

from app.domain.interfaces.embedder import Embedder
from app.config.secrets import secrets


class OpenAIEmbedder(Embedder):
    """Embedder using OpenAI's embedding models."""
    
    def __init__(self, model_name: str = "text-embedding-ada-002"):
        self.model_name = model_name
        self.client = OpenAI(api_key=secrets.openai_api_key)
        
        # Set dimension based on model
        self.dimension = self._get_dimension(model_name)
    
    def _get_dimension(self, model_name: str) -> int:
        """Get embedding dimension for a model."""
        dimensions = {
            "text-embedding-ada-002": 1536,
            "text-embedding-3-small": 1536,
            "text-embedding-3-large": 3072,
        }
        return dimensions.get(model_name, 1536)
    
    def embed_text(self, text: str, **kwargs) -> List[float]:
        """Embed a single text."""
        response = self.client.embeddings.create(
            model=self.model_name,
            input=text
        )
        return response.data[0].embedding
    
    def embed_texts(self, texts: List[str], **kwargs) -> List[List[float]]:
        """Embed multiple texts."""
        # OpenAI has a limit of 2048 inputs per request
        all_embeddings = []
        
        for i in range(0, len(texts), 2048):
            batch = texts[i:i + 2048]
            response = self.client.embeddings.create(
                model=self.model_name,
                input=batch
            )
            all_embeddings.extend([item.embedding for item in response.data])
        
        return all_embeddings
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of the embedding vectors."""
        return self.dimension
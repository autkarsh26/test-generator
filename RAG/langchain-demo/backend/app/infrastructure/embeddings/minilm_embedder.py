from sentence_transformers import SentenceTransformer
from app.domain.interfaces.embedder import Embedder


class MiniLMEmbedder(Embedder):

    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")

    def embed_text(self, text, **kwargs):
        return self.model.encode(text).tolist()

    def embed_texts(self, texts, **kwargs):
        return self.model.encode(texts).tolist()

    def embed_query(self, text, **kwargs):
        return self.embed_text(text)

    def get_embedding_dimension(self):
        return self.model.get_embedding_dimension()
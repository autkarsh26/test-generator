import sys
import os

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")

sys.path.insert(0, BACKEND_DIR)

from app.infrastructure.loaders.swagger_loader import SwaggerLoader
from app.infrastructure.cleaners.swagger_cleaner import SwaggerCleaner
from app.infrastructure.splitters.swagger_splitter import SwaggerSplitter
from app.infrastructure.embeddings.minilm_embedder import MiniLMEmbedder
from app.infrastructure.vectorstores.chroma_store import ChromaVectorStore


def run():

    # Replace ur swagger url here
    swagger_url = "https://petstore.swagger.io/v2/swagger.json"

    loader = SwaggerLoader()
    cleaner = SwaggerCleaner()
    splitter = SwaggerSplitter()
    embedder = MiniLMEmbedder()
    store = ChromaVectorStore(collection_name="documents")

    print("STEP 1 Loading Swagger...")
    docs = loader.load(swagger_url)

    print("Loaded docs:", len(docs))

    print("STEP 2 Cleaning...")
    for doc in docs:
        doc["content"] = cleaner.clean(doc["content"])

    print("STEP 3 Splitting...")
    chunks = splitter.split_documents(docs)

    print("Total chunks:", len(chunks))

    print("STEP 4 Embedding...")
    texts = [c["content"] for c in chunks]
    vectors = embedder.embed_texts(texts)

    print("STEP 5 Preparing docs...")

    vector_docs = []

    for i, chunk in enumerate(chunks):
        vector_docs.append({
            "id": chunk["id"],
            "content": chunk["content"],
            "metadata": chunk["metadata"],
            "embedding": vectors[i],
            "source_type": "swagger"
        })

    print("STEP 6 Saving to Chroma...")
    store.add_documents(vector_docs)

    print("DONE ✅")
    print("Stored vectors:", store.count())


if __name__ == "__main__":
    run()



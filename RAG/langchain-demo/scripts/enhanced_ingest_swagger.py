"""Enhanced Swagger Ingestion - Clean, structured embedding pipeline"""

import sys
import os

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")

sys.path.insert(0, BACKEND_DIR)

from app.infrastructure.loaders.swagger_loader import SwaggerLoader
from app.infrastructure.cleaners.enhanced_swagger_cleaner import EnhancedSwaggerCleaner
from app.infrastructure.splitters.swagger_splitter import SwaggerSplitter
from app.infrastructure.embeddings.minilm_embedder import MiniLMEmbedder
from app.infrastructure.vectorstores.chroma_store import ChromaVectorStore


def run(swagger_url: str = None, collection_name: str = "swagger_docs"):
    """
    Enhanced ingestion pipeline for Swagger documentation.
    
    Args:
        swagger_url: URL or path to Swagger/OpenAPI spec
        collection_name: Name for the ChromaDB collection
    """
    
    # Default Swagger URL if not provided
    if swagger_url is None:
        swagger_url = "https://petstore.swagger.io/v2/swagger.json"
    
    # Initialize components
    print("🔄 Initializing components...")
    loader = SwaggerLoader()
    cleaner = EnhancedSwaggerCleaner()
    splitter = SwaggerSplitter()
    embedder = MiniLMEmbedder()
    store = ChromaVectorStore(collection_name=collection_name)
    
    # Step 1: Load Swagger
    print("\n📥 STEP 1: Loading Swagger/OpenAPI specification...")
    try:
        docs = loader.load(swagger_url)
        print(f"   ✅ Loaded {len(docs)} API endpoints")
    except Exception as e:
        print(f"   ❌ Error loading Swagger: {e}")
        return
    
    # Step 2: Clean documents
    print("\n🧹 STEP 2: Cleaning API documentation...")
    cleaned_docs = []
    for doc in docs:
        cleaned_content = cleaner.clean(doc.get("content", ""))
        cleaned_metadata = cleaner.clean_metadata(doc.get("metadata", {}))
        
        if cleaned_content:  # Only add non-empty documents
            cleaned_docs.append({
                **doc,
                "content": cleaned_content,
                "metadata": cleaned_metadata
            })
    
    print(f"   ✅ Cleaned {len(cleaned_docs)} documents")
    
    # Step 3: Split into chunks
    print("\n✂️ STEP 3: Splitting into semantic chunks...")
    chunks = splitter.split_documents(cleaned_docs)
    print(f"   ✅ Created {len(chunks)} chunks")
    
    # Step 4: Embed chunks
    print("\n🔢 STEP 4: Generating embeddings...")
    texts = [c["content"] for c in chunks]
    try:
        vectors = embedder.embed_texts(texts)
        print(f"   ✅ Generated {len(vectors)} embeddings")
    except Exception as e:
        print(f"   ❌ Error generating embeddings: {e}")
        return
    
    # Step 5: Prepare for vector store
    print("\n📦 STEP 5: Preparing documents for storage...")
    vector_docs = []
    for i, chunk in enumerate(chunks):
        # Ensure metadata is clean
        sanitized_metadata = cleaner.clean_metadata(chunk.get("metadata", {}))
        
        vector_docs.append({
            "id": chunk.get("id", f"chunk_{i}"),
            "content": chunk.get("content", ""),
            "metadata": sanitized_metadata,
            "embedding": vectors[i],
            "source_type": "swagger"
        })
    
    print(f"   ✅ Prepared {len(vector_docs)} vector documents")
    
    # Step 6: Store in vector database
    print("\n💾 STEP 6: Storing in vector database...")
    
    # Clear existing collection to avoid duplicates
    try:
        store.clear()
        print("   🗑️ Cleared existing collection")
    except:
        pass
    
    # Add new documents
    store.add_documents(vector_docs)
    
    # Verify storage
    count = store.count()
    print(f"   ✅ Stored {count} documents in collection '{collection_name}'")
    
    print("\n" + "="*50)
    print("🎉 INGESTION COMPLETE!")
    print("="*50)
    print(f"\n📊 Summary:")
    print(f"   - Endpoints loaded: {len(docs)}")
    print(f"   - Documents cleaned: {len(cleaned_docs)}")
    print(f"   - Chunks created: {len(chunks)}")
    print(f"   - Vectors stored: {count}")
    print(f"   - Collection: {collection_name}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Enhanced Swagger Ingestion")
    parser.add_argument("--url", type=str, help="Swagger URL or file path")
    parser.add_argument("--collection", type=str, default="swagger_docs", 
                        help="Collection name for vector store")
    
    args = parser.parse_args()
    
    run(swagger_url=args.url, collection_name=args.collection)
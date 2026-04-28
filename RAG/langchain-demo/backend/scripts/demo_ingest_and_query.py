import os
import sys
import tempfile
import json
from pathlib import Path

REQUIRED = [
    'sentence_transformers',
    'chromadb',
    'rank_bm25',
    'jsonref',
    'yaml',
    'requests'
]

missing = []
for pkg in REQUIRED:
    try:
        __import__(pkg)
    except Exception:
        missing.append(pkg)

if missing:
    print("Missing packages:", missing)
    print("Install with: pip install -r ../requirements_agent.txt (from backend folder)")
    sys.exit(2)

import requests

from app.ingest.swagger_loader import ingest_multiple_swagger
from app.retrieval.retriever import EnsembleRetriever


def download_petstore(dest: str) -> str:
    url = "https://petstore.swagger.io/v2/swagger.json"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    Path(dest).write_text(r.text, encoding='utf-8')
    return dest


def main():
    backend_root = Path(__file__).resolve().parent.parent
    tmpdir = backend_root / 'data' / 'chroma_demo'
    tmpdir.mkdir(parents=True, exist_ok=True)

    swagger_file = backend_root / 'data' / 'swagger_petstore.json'
    print('Downloading petstore swagger...')
    download_petstore(swagger_file)

    print('Ingesting and splitting swagger...')
    chunks = ingest_multiple_swagger([str(swagger_file)])
    print(f'Created {len(chunks)} endpoint chunks')

    persist_dir = str(tmpdir)
    print('Initializing retriever with ChromaDB persist dir:', persist_dir)
    retriever = EnsembleRetriever(persist_directory=persist_dir)

    print('Indexing chunks (this may take a moment)')
    retriever.index(chunks)

    query = 'get pet by id'
    print(f'Querying for: {query}')
    results = retriever.retrieve(query, top_k=5)

    print('\nTop results:')
    for i, r in enumerate(results):
        print('---')
        print('rank:', i)
        print('metadata:', r.get('metadata'))
        print('ensemble_score:', r.get('ensemble_score'))
        print('rerank_score:', r.get('rerank_score'))
        print('document snippet:', (r.get('document') or '')[:400])


if __name__ == '__main__':
    main()

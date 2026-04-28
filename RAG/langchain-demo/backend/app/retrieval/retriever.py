from typing import List, Dict, Optional, Any, Tuple
from pathlib import Path
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
    from sentence_transformers import CrossEncoder
except Exception:
    SentenceTransformer = None
    CrossEncoder = None

try:
    import chromadb
    from chromadb.config import Settings
except Exception:
    chromadb = None

try:
    from rank_bm25 import BM25Okapi
except Exception:
    BM25Okapi = None

import hashlib
import json


class EmbeddingModel:
    def __init__(self, model_name: str = "bge-base-en-v1.5"):
        if SentenceTransformer is None:
            raise RuntimeError("sentence-transformers is required for embeddings")
        # Try to load the requested model; on failure fall back to a common public model
        try:
            self.model = SentenceTransformer(model_name)
            self.model_name = model_name
        except Exception:
            # Fallback to a smaller local model to keep demo runnable
            fallback = "all-MiniLM-L6-v2"
            try:
                self.model = SentenceTransformer(fallback)
                self.model_name = fallback
            except Exception as e:
                raise RuntimeError(f"Failed to load embedding models: {e}")

    def embed(self, texts: List[str]) -> List[List[float]]:
        return self.model.encode(texts, convert_to_numpy=True).tolist()


class ChromaIndex:
    def __init__(self, persist_directory: str):
        if chromadb is None:
            raise RuntimeError("chromadb is required for ChromaIndex")
        try:
            self.client = chromadb.Client(Settings(chroma_db_impl="duckdb+parquet", persist_directory=persist_directory))
        except Exception:
            # Fallback to default client constructor for newer chroma versions or migration requirements
            self.client = chromadb.Client()
        # single collection for endpoints
        try:
            self.collection = self.client.create_collection(name="endpoints")
        except Exception:
            # If collection exists or create_collection signature differs, try get
            try:
                self.collection = self.client.get_collection(name="endpoints")
            except Exception:
                # last-resort: create without name
                self.collection = self.client.create_collection("endpoints")

    def upsert(self, ids: List[str], metadatas: List[Dict[str, Any]], documents: List[str], embeddings: Optional[List[List[float]]] = None):
        self.collection.upsert(ids=ids, metadatas=metadatas, documents=documents, embeddings=embeddings)

    def query(self, query_embeddings: List[float], top_k: int = 10, metadata_filter: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        results = self.collection.query(query_embeddings=[query_embeddings], n_results=top_k, where=metadata_filter)
        # chroma returns dict with ids, distances, metadatas, documents
        out = []
        for i, id_ in enumerate(results.get('ids', [[]])[0]):
            out.append({
                'id': id_,
                'document': results.get('documents', [[]])[0][i],
                'metadata': results.get('metadatas', [[]])[0][i],
                'distance': results.get('distances', [[]])[0][i],
            })
        return out


class EnsembleRetriever:
    def __init__(self, persist_directory: str, embedding_model_name: str = "bge-base-en-v1.5", reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.embedder = EmbeddingModel(embedding_model_name)
        self.chroma = ChromaIndex(persist_directory)
        self.bm25 = None
        self.bm25_docs: List[str] = []
        self.bm25_tokenized: List[List[str]] = []
        self.reranker = None
        if CrossEncoder is not None:
            try:
                self.reranker = CrossEncoder(reranker_model)
            except Exception:
                self.reranker = None

    def index(self, chunks: List[Dict[str, Any]]):
        docs: List[str] = []
        metadatas: List[Dict[str, Any]] = []
        ids: List[str] = []
        for c in chunks:
            doc_text = json.dumps({
                'path': c.get('path'),
                'method': c.get('method'),
                'operationId': c.get('operationId'),
                'summary': c.get('summary'),
                'parameters': c.get('parameters'),
                'requestBody': c.get('requestBody'),
                'responses': c.get('responses')
            }, default=str)
            docs.append(doc_text)
            metadatas.append({
                'path': c.get('path'),
                'method': c.get('method'),
                'tags': c.get('tags'),
                'source_file': c.get('source_file'),
                'x-controller': c.get('x-controller')
            })
            ids.append(hashlib.sha1(doc_text.encode('utf-8')).hexdigest())

        embeddings = self.embedder.embed(docs)
        self.chroma.upsert(ids=ids, metadatas=metadatas, documents=docs, embeddings=embeddings)

        # Build BM25
        if BM25Okapi is not None:
            tokenized = [d.split() for d in docs]
            self.bm25 = BM25Okapi(tokenized)
            self.bm25_docs = docs
            self.bm25_tokenized = tokenized

    def _bm25_scores(self, query: str, k: int = 10) -> List[Tuple[int, float]]:
        if self.bm25 is None:
            return []
        tokenized_query = query.split()
        scores = self.bm25.get_scores(tokenized_query)
        ranked = sorted(list(enumerate(scores)), key=lambda x: x[1], reverse=True)[:k]
        return ranked

    def retrieve(self, query: str, top_k_dense: int = 10, top_k_bm25: int = 10, top_k: int = 3, metadata_filter: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        q_emb = self.embedder.embed([query])[0]
        dense_results = self.chroma.query(q_emb, top_k=top_k_dense, metadata_filter=metadata_filter)

        bm25_ranked = self._bm25_scores(query, k=top_k_bm25)
        bm25_results = []
        for idx, score in bm25_ranked:
            bm25_results.append({'id': str(idx), 'document': self.bm25_docs[idx], 'bm25_score': float(score)})

        # Merge candidates (use document text as key) and compute combined score
        candidates: Dict[str, Dict[str, Any]] = {}
        for i, d in enumerate(dense_results):
            key = d['document']
            candidates[key] = {'document': d['document'], 'metadata': d.get('metadata'), 'dense_distance': d.get('distance'), 'dense_rank': i}
        for i, b in enumerate(bm25_results):
            key = b['document']
            if key in candidates:
                candidates[key]['bm25_score'] = b['bm25_score']
            else:
                candidates[key] = {'document': b['document'], 'bm25_score': b['bm25_score'], 'bm25_rank': i}

        # Prepare reranking input
        items = list(candidates.values())
        # basic score normalization and combination
        for it in items:
            dense = 1.0 / (1.0 + float(it.get('dense_distance', 1.0))) if 'dense_distance' in it else 0.0
            bm = float(it.get('bm25_score', 0.0))
            it['ensemble_score'] = dense + bm

        # Keep top 20 for reranking
        items = sorted(items, key=lambda x: x['ensemble_score'], reverse=True)[:20]

        if self.reranker is not None:
            pairs = [(query, it['document']) for it in items]
            try:
                scores = self.reranker.predict(pairs)
                for it, s in zip(items, scores):
                    it['rerank_score'] = float(s)
                items = sorted(items, key=lambda x: x.get('rerank_score', x['ensemble_score']), reverse=True)
            except Exception:
                pass

        return items[:top_k]

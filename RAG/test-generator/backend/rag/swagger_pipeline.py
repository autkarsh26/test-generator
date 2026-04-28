"""
Swagger/OpenAPI RAG Pipeline
────────────────────────────
Each source has its own:
  - Loader    : parse OpenAPI JSON/YAML into structured documents
  - Splitter  : endpoint-aware chunking (one chunk per endpoint+method)
  - Embedder  : OpenAI text-embedding-3-small with swagger-specific metadata
  - Retriever : ChromaDB collection `swagger_endpoints` with metadata filter
"""

from __future__ import annotations

import json
import yaml
import uuid
import logging
import os
from typing import Any, Dict, List, Optional, Tuple

import chromadb
from chromadb.utils import embedding_functions
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

from config.settings import settings

logger = logging.getLogger(__name__)

# ── Collection name for Swagger ───────────────────────────────────────────────
SWAGGER_COLLECTION = "swagger_endpoints"

os.environ.setdefault("CHROMA_OPENAI_API_KEY", settings.CHROMA_OPENAI_API_KEY)
# ═══════════════════════════════════════════════════════════════════════════════
# LOADER
# ═══════════════════════════════════════════════════════════════════════════════

class SwaggerLoader:
    """
    Parses OpenAPI 2.x / 3.x specs (JSON or YAML) into a flat list of
    endpoint documents.  Each document represents one HTTP method on one path.
    """

    def load_from_text(self, content: str, source_name: str) -> List[Document]:
        """Load from raw JSON/YAML string."""
        try:
            spec = json.loads(content)
        except json.JSONDecodeError:
            try:
                spec = yaml.safe_load(content)
            except yaml.YAMLError as e:
                raise ValueError(f"Cannot parse Swagger spec: {e}")
        return self._parse_spec(spec, source_name)

    def load_from_dict(self, spec: Dict, source_name: str) -> List[Document]:
        return self._parse_spec(spec, source_name)

    def _parse_spec(self, spec: Dict, source_name: str) -> List[Document]:
        docs: List[Document] = []

        # Detect version
        openapi_version = spec.get("openapi", spec.get("swagger", "2.0"))
        info = spec.get("info", {})
        api_title = info.get("title", source_name)
        api_version = info.get("version", "unknown")
        base_url = self._extract_base_url(spec)

        # Resolve components/definitions for schema expansion
        components = spec.get("components", spec.get("definitions", {}))
        if "components" in spec:
            schemas = spec["components"].get("schemas", {})
        else:
            schemas = components  # swagger 2.x

        paths = spec.get("paths", {})

        for path, path_item in paths.items():
            if not isinstance(path_item, dict):
                continue
            # Shared params at path level
            path_params = path_item.get("parameters", [])

            for method in ["get", "post", "put", "patch", "delete", "options", "head"]:
                operation = path_item.get(method)
                if not operation or not isinstance(operation, dict):
                    continue

                doc = self._build_endpoint_doc(
                    path=path,
                    method=method.upper(),
                    operation=operation,
                    path_params=path_params,
                    schemas=schemas,
                    api_title=api_title,
                    api_version=api_version,
                    base_url=base_url,
                    source_name=source_name,
                )
                docs.append(doc)

        logger.info(f"[SwaggerLoader] Loaded {len(docs)} endpoints from '{source_name}'")
        return docs

    def _extract_base_url(self, spec: Dict) -> str:
        if "servers" in spec and spec["servers"]:
            return spec["servers"][0].get("url", "")
        # Swagger 2.x
        host = spec.get("host", "")
        base = spec.get("basePath", "")
        schemes = spec.get("schemes", ["https"])
        scheme = schemes[0] if schemes else "https"
        if host:
            return f"{scheme}://{host}{base}"
        return base

    def _build_endpoint_doc(
        self,
        path: str,
        method: str,
        operation: Dict,
        path_params: List,
        schemas: Dict,
        api_title: str,
        api_version: str,
        base_url: str,
        source_name: str,
    ) -> Document:
        op_id = operation.get("operationId", f"{method}_{path.replace('/', '_')}")
        summary = operation.get("summary", "")
        description = operation.get("description", "")
        tags = operation.get("tags", [])
        deprecated = operation.get("deprecated", False)

        # Parameters
        all_params = path_params + operation.get("parameters", [])
        params_text = self._format_parameters(all_params, schemas)

        # Request body (OpenAPI 3.x)
        req_body_text = ""
        request_schema = {}
        req_body = operation.get("requestBody")
        if req_body:
            req_body_text, request_schema = self._format_request_body(req_body, schemas)

        # Swagger 2.x body parameter
        body_params = [p for p in all_params if p.get("in") == "body"]
        if body_params and not req_body_text:
            req_body_text, request_schema = self._format_swagger2_body(body_params, schemas)

        # Responses
        responses_text = self._format_responses(operation.get("responses", {}), schemas)

        # Security
        security = operation.get("security", [])
        security_text = f"Security: {json.dumps(security)}" if security else ""

        # Build human-readable content
        content_parts = [
            f"API: {api_title} (v{api_version})",
            f"Endpoint: {method} {path}",
            f"Operation ID: {op_id}",
        ]
        if summary:
            content_parts.append(f"Summary: {summary}")
        if description:
            content_parts.append(f"Description: {description}")
        if tags:
            content_parts.append(f"Tags: {', '.join(tags)}")
        if deprecated:
            content_parts.append("⚠️ DEPRECATED")
        if base_url:
            content_parts.append(f"Base URL: {base_url}")
        if params_text:
            content_parts.append(f"\nParameters:\n{params_text}")
        if req_body_text:
            content_parts.append(f"\nRequest Body:\n{req_body_text}")
        if responses_text:
            content_parts.append(f"\nResponses:\n{responses_text}")
        if security_text:
            content_parts.append(security_text)

        page_content = "\n".join(content_parts)

        metadata = {
            "source_type": "swagger",
            "source_name": source_name,
            "api_title": api_title,
            "api_version": api_version,
            "path": path,
            "method": method,
            "operation_id": op_id,
            "tags": json.dumps(tags),
            "has_request_body": bool(req_body_text),
            "request_schema_json": json.dumps(request_schema),
            "base_url": base_url,
            "deprecated": deprecated,
        }

        return Document(page_content=page_content, metadata=metadata)

    def _format_parameters(self, params: List[Dict], schemas: Dict) -> str:
        if not params:
            return ""
        lines = []
        for p in params:
            loc = p.get("in", "")
            name = p.get("name", "")
            required = p.get("required", False)
            ptype = p.get("type", p.get("schema", {}).get("type", "any"))
            desc = p.get("description", "")
            req_marker = " [required]" if required else " [optional]"
            lines.append(f"  - {name} ({loc}, {ptype}){req_marker}: {desc}")
        return "\n".join(lines)

    def _format_request_body(self, req_body: Dict, schemas: Dict) -> Tuple[str, Dict]:
        content = req_body.get("content", {})
        required = req_body.get("required", False)
        lines = [f"Required: {required}"]
        schema_obj = {}
        for media_type, media_obj in content.items():
            schema_ref = media_obj.get("schema", {})
            schema_obj = self._resolve_schema(schema_ref, schemas, depth=0)
            lines.append(f"Content-Type: {media_type}")
            lines.append(f"Schema: {json.dumps(schema_obj, indent=2)}")
        return "\n".join(lines), schema_obj

    def _format_swagger2_body(self, params: List[Dict], schemas: Dict) -> Tuple[str, Dict]:
        lines = []
        schema_obj = {}
        for p in params:
            schema_ref = p.get("schema", {})
            schema_obj = self._resolve_schema(schema_ref, schemas, depth=0)
            lines.append(f"Schema: {json.dumps(schema_obj, indent=2)}")
        return "\n".join(lines), schema_obj

    def _format_responses(self, responses: Dict, schemas: Dict) -> str:
        lines = []
        for code, resp in responses.items():
            desc = resp.get("description", "")
            lines.append(f"  {code}: {desc}")
            # OpenAPI 3.x
            content = resp.get("content", {})
            for media_type, media_obj in content.items():
                schema_ref = media_obj.get("schema", {})
                schema = self._resolve_schema(schema_ref, schemas, depth=0)
                if schema:
                    lines.append(f"    Schema ({media_type}): {json.dumps(schema)[:200]}")
        return "\n".join(lines)

    def _resolve_schema(self, schema: Dict, schemas: Dict, depth: int) -> Dict:
        if depth > 3:
            return schema
        if "$ref" in schema:
            ref = schema["$ref"]
            name = ref.split("/")[-1]
            resolved = schemas.get(name, {})
            return self._resolve_schema(resolved, schemas, depth + 1)
        if schema.get("type") == "object":
            props = schema.get("properties", {})
            resolved_props = {}
            for k, v in props.items():
                resolved_props[k] = self._resolve_schema(v, schemas, depth + 1)
            return {**schema, "properties": resolved_props}
        if schema.get("type") == "array":
            items = self._resolve_schema(schema.get("items", {}), schemas, depth + 1)
            return {**schema, "items": items}
        return schema


# ═══════════════════════════════════════════════════════════════════════════════
# SPLITTER
# ═══════════════════════════════════════════════════════════════════════════════

class SwaggerSplitter:
    """
    Swagger endpoints are already atomic (one doc = one endpoint).
    For very long endpoint docs we do a secondary character split,
    but we ALWAYS keep the metadata header intact as the first chunk.
    """

    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split(self, documents: List[Document]) -> List[Document]:
        result = []
        for doc in documents:
            if len(doc.page_content) <= self.chunk_size:
                result.append(doc)
            else:
                # Split preserving metadata
                chunks = self._split_doc(doc)
                result.extend(chunks)
        logger.info(f"[SwaggerSplitter] {len(documents)} docs → {len(result)} chunks")
        return result

    def _split_doc(self, doc: Document) -> List[Document]:
        text = doc.page_content
        chunks = []
        start = 0
        chunk_idx = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunk_text = text[start:end]
            meta = {**doc.metadata, "chunk_index": chunk_idx}
            chunks.append(Document(page_content=chunk_text, metadata=meta))
            start += self.chunk_size - self.chunk_overlap
            chunk_idx += 1
        return chunks


# ═══════════════════════════════════════════════════════════════════════════════
# EMBEDDER  (wraps ChromaDB + OpenAI embeddings)
# ═══════════════════════════════════════════════════════════════════════════════

class SwaggerEmbedder:
    """
    Embeds Swagger chunks and stores them in the `swagger_endpoints`
    ChromaDB collection.  Metadata is stored verbatim for later filtering.
    """

    def __init__(self):
        self._client = None
        self._collection = None

    def _get_collection(self):
        if self._collection is None:
            self._client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
            ef = embedding_functions.OpenAIEmbeddingFunction(
                api_key=settings.OPENAI_API_KEY,
                model_name=settings.OPENAI_EMBEDDING_MODEL,
            )
            self._collection = self._client.get_or_create_collection(
                name=SWAGGER_COLLECTION,
                embedding_function=ef,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def embed_and_store(self, documents: List[Document]) -> int:
        collection = self._get_collection()
        ids, texts, metas = [], [], []
        for doc in documents:
            doc_id = str(uuid.uuid4())
            ids.append(doc_id)
            texts.append(doc.page_content)
            # ChromaDB requires all metadata values to be str/int/float/bool
            clean_meta = {
                k: (v if isinstance(v, (str, int, float, bool)) else str(v))
                for k, v in doc.metadata.items()
            }
            metas.append(clean_meta)

        # Batch insert (max 500 per call)
        batch = 500
        for i in range(0, len(ids), batch):
            collection.add(
                ids=ids[i:i+batch],
                documents=texts[i:i+batch],
                metadatas=metas[i:i+batch],
            )
        logger.info(f"[SwaggerEmbedder] Stored {len(ids)} chunks in '{SWAGGER_COLLECTION}'")
        return len(ids)

    def delete_source(self, source_name: str):
        """Remove all chunks from a specific swagger source."""
        collection = self._get_collection()
        collection.delete(where={"source_name": source_name})
        logger.info(f"[SwaggerEmbedder] Deleted chunks for source '{source_name}'")


# ═══════════════════════════════════════════════════════════════════════════════
# RETRIEVER
# ═══════════════════════════════════════════════════════════════════════════════

class SwaggerRetriever:
    """
    Semantic retrieval from the swagger_endpoints collection.
    Supports:
      - top-k vector search
      - optional method/tag filters
      - re-ranking by endpoint relevance score
    """

    def __init__(self):
        self._client = None
        self._collection = None
        self._embeddings = OpenAIEmbeddings(
            model=settings.OPENAI_EMBEDDING_MODEL,
            api_key=settings.OPENAI_API_KEY,
        )

    def _get_collection(self):
        if self._collection is None:
            self._client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
            ef = embedding_functions.OpenAIEmbeddingFunction(
                api_key=settings.OPENAI_API_KEY,
                model_name=settings.OPENAI_EMBEDDING_MODEL,
            )
            self._collection = self._client.get_or_create_collection(
                name=SWAGGER_COLLECTION,
                embedding_function=ef,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def retrieve(
        self,
        query: str,
        top_k: int = None,
        method_filter: Optional[str] = None,
        source_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        top_k = top_k or settings.TOP_K_RETRIEVAL
        collection = self._get_collection()

        # Build optional where clause
        where = {}
        if method_filter:
            where["method"] = method_filter.upper()
        if source_filter:
            where["source_name"] = source_filter

        query_params: Dict[str, Any] = {
            "query_texts": [query],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            query_params["where"] = where

        try:
            results = collection.query(**query_params)
        except Exception as e:
            logger.error(f"[SwaggerRetriever] Query failed: {e}")
            return []

        docs = []
        for i, (text, meta, dist) in enumerate(zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        )):
            relevance = 1.0 - dist  # cosine distance → similarity
            docs.append({
                "content": text,
                "metadata": meta,
                "relevance_score": round(relevance, 4),
                "rank": i + 1,
            })
        return docs

    def rerank(self, docs: List[Dict], query: str, top_k: int = None) -> List[Dict]:
        """
        Simple keyword-boosted re-ranking.
        Boosts docs whose endpoint path/summary contain query keywords.
        In production, replace with a cross-encoder or Cohere rerank.
        """
        top_k = top_k or settings.RERANK_TOP_K
        query_lower = query.lower()
        keywords = set(query_lower.split())

        for doc in docs:
            boost = 0.0
            path = doc["metadata"].get("path", "").lower()
            op_id = doc["metadata"].get("operation_id", "").lower()
            content = doc["content"].lower()
            for kw in keywords:
                if kw in path:
                    boost += 0.15
                if kw in op_id:
                    boost += 0.10
                if kw in content:
                    boost += 0.05
            doc["rerank_score"] = round(doc["relevance_score"] + boost, 4)

        docs.sort(key=lambda x: x["rerank_score"], reverse=True)
        return docs[:top_k]

    def get_all_sources(self) -> List[str]:
        collection = self._get_collection()
        try:
            res = collection.get(include=["metadatas"])
            sources = list({m.get("source_name", "") for m in res["metadatas"]})
            return [s for s in sources if s]
        except Exception:
            return []


# ═══════════════════════════════════════════════════════════════════════════════
# PIPELINE  (façade that wires all 4 components)
# ═══════════════════════════════════════════════════════════════════════════════

class SwaggerRAGPipeline:
    def __init__(self):
        self.loader = SwaggerLoader()
        self.splitter = SwaggerSplitter(
            chunk_size=settings.SWAGGER_CHUNK_SIZE,
            chunk_overlap=settings.SWAGGER_CHUNK_OVERLAP,
        )
        self.embedder = SwaggerEmbedder()
        self.retriever = SwaggerRetriever()

    def ingest(self, content: str, source_name: str) -> int:
        docs = self.loader.load_from_text(content, source_name)
        chunks = self.splitter.split(docs)
        return self.embedder.embed_and_store(chunks)

    def ingest_dict(self, spec: Dict, source_name: str) -> int:
        docs = self.loader.load_from_dict(spec, source_name)
        chunks = self.splitter.split(docs)
        return self.embedder.embed_and_store(chunks)

    def search(self, query: str, top_k: int = None, rerank: bool = True) -> List[Dict]:
        docs = self.retriever.retrieve(query, top_k=top_k or settings.TOP_K_RETRIEVAL)
        if rerank and docs:
            docs = self.retriever.rerank(docs, query, top_k=settings.RERANK_TOP_K)
        return docs


# Singleton
swagger_rag = SwaggerRAGPipeline()

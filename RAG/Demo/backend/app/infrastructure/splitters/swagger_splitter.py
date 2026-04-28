from typing import List, Dict, Any
import json

from app.domain.interfaces.splitter import Splitter


class SwaggerSplitter(Splitter):
    """
    Smart Swagger splitter:
    one endpoint -> multiple semantic chunks
    """

    def split(self, text: str, **kwargs):
        return []

    def split_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[Dict[str, Any]]:
        all_chunks = []

        for doc in documents:
            chunks = self._split_doc(doc)
            all_chunks.extend(chunks)

        return all_chunks

    def _serialize_metadata_value(self, value: Any) -> str:
        """Serialize complex metadata values to strings for Chroma compatibility."""
        if isinstance(value, (dict, list)):
            return json.dumps(value, default=str)
        return str(value) if value is not None else ""

    def _sanitize_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Convert complex metadata values to Chroma-compatible strings."""
        sanitized = {}
        for key, value in metadata.items():
            if isinstance(value, (dict, list)):
                sanitized[key] = self._serialize_metadata_value(value)
            elif value is not None:
                sanitized[key] = value
        return sanitized

    def _split_doc(self, doc: Dict[str, Any]) -> List[Dict[str, Any]]:
        chunks = []

        base_id = doc.get("id", "unknown")
        title = doc.get("title", "")
        content = doc.get("content", "")
        metadata = doc.get("metadata", {})
        
        # Sanitize metadata for Chroma compatibility
        sanitized_metadata = self._sanitize_metadata(metadata)

        # MAIN CHUNK
        chunks.append({
            "id": f"{base_id}_main",
            "content": content,
            "metadata": {
                **sanitized_metadata,
                "title": title,
                "chunk_type": "main"
            }
        })

        # PARAMETERS
        params = metadata.get("parameters", [])
        if params:
            param_text = "\n".join([
                f'{p.get("name")} ({p.get("in")}): {p.get("description","")}'
                for p in params
            ])

            chunks.append({
                "id": f"{base_id}_params",
                "content": param_text,
                "metadata": {
                    **sanitized_metadata,
                    "title": title,
                    "chunk_type": "parameters"
                }
            })

        # REQUEST BODY
        request_body = metadata.get("request_body")
        if request_body:
            chunks.append({
                "id": f"{base_id}_request",
                "content": str(request_body),
                "metadata": {
                    **sanitized_metadata,
                    "title": title,
                    "chunk_type": "request_body"
                }
            })

        # RESPONSES
        responses = metadata.get("responses", {})
        if responses:
            response_text = "\n".join([
                f"{code}: {data.get('description','')}"
                for code, data in responses.items()
            ])

            chunks.append({
                "id": f"{base_id}_responses",
                "content": response_text,
                "metadata": {
                    **sanitized_metadata,
                    "title": title,
                    "chunk_type": "responses"
                }
            })

        return chunks
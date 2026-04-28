import json
from typing import Any, Dict, List
from pathlib import Path

try:
    import yaml
except Exception:
    yaml = None

try:
    import jsonref
except Exception:
    jsonref = None


def load_swagger(path: str) -> Dict[str, Any]:
    """Load a Swagger/OpenAPI file (json or yaml) and return a resolved dict.

    Resolves internal $ref pointers when jsonref is available. Returns raw dict if resolver not available.
    """
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if path.lower().endswith(('.yaml', '.yml')):
        if yaml is None:
            raise RuntimeError("pyyaml is required to load YAML swagger files")
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)

    if jsonref is not None:
        try:
            # Replace refs with actual objects
            data = jsonref.JsonRef.replace_refs(data)
        except Exception:
            # best-effort: return data even if replace_refs fails
            pass

    return data


def hierarchical_split(swagger: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Produce a list of endpoint chunks by Path -> Method -> Operation.

    Each chunk contains full request/response schema (best-effort), metadata such as tags, operationId, and any vendor extensions.
    """
    chunks: List[Dict[str, Any]] = []
    paths = swagger.get('paths', {})

    components = swagger.get('components', {})

    for path, methods in paths.items():
        for method, operation in methods.items():
            if method.lower() not in ('get', 'post', 'put', 'delete', 'patch', 'head', 'options'):
                continue
            chunk: Dict[str, Any] = {
                'path': path,
                'method': method.lower(),
                'operationId': operation.get('operationId'),
                'tags': operation.get('tags', []),
                'summary': operation.get('summary'),
                'description': operation.get('description'),
                'parameters': [],
                'requestBody': None,
                'responses': {},
                'x-controller': operation.get('x-controller') or (operation.get('tags') or [None])[0],
                'raw_operation': operation,
            }

            # parameters (path/query/header) - resolved if possible
            params = operation.get('parameters', [])
            resolved_params = []
            for p in params:
                resolved_params.append(p)
            chunk['parameters'] = resolved_params

            # requestBody
            request_body = operation.get('requestBody')
            if request_body:
                chunk['requestBody'] = request_body

            # responses
            responses = operation.get('responses', {})
            chunk['responses'] = responses

            # Add pointers to components for convenience
            if components:
                chunk['components'] = components

            chunks.append(chunk)

    return chunks


def ingest_multiple_swagger(paths: List[str]) -> List[Dict[str, Any]]:
    """Ingest multiple swagger files and return flattened endpoint chunks across all files."""
    all_chunks: List[Dict[str, Any]] = []
    for p in paths:
        swagger = load_swagger(p)
        chunks = hierarchical_split(swagger)
        # attach source file info
        for c in chunks:
            c['source_file'] = str(p)
        all_chunks.extend(chunks)
    return all_chunks

from typing import List, Dict, Any


def validate_tests_against_swagger(tests: List[Dict[str, Any]], swagger_chunk: Dict[str, Any]) -> Dict[str, Any]:
    """Validate generated test cases against a single swagger endpoint chunk.

    Returns a dict with keys: valid (bool), issues (list of str), details (optional per-test feedback).
    The function checks:
    - Expected status codes are in swagger responses
    - Referenced response schema types exist (best-effort)
    - Required headers declared in parameters are present in test headers
    """
    issues = []
    details = []
    responses = swagger_chunk.get('responses', {}) or {}
    params = swagger_chunk.get('parameters', []) or []

    # Normalize allowed status codes to strings and ints for flexible matching
    allowed_statuses_str = set(str(k) for k in responses.keys())
    try:
        allowed_statuses_int = set(int(k) for k in responses.keys() if str(k).isdigit())
    except Exception:
        allowed_statuses_int = set()

    required_headers = set()
    for p in params:
        if p.get('in') == 'header' and p.get('required'):
            required_headers.add(p.get('name'))

    fix_instructions = []

    for t in tests:
        t_issues = []
        expected = t.get('expected_result', {})
        status_raw = expected.get('status_code')
        status_str = str(status_raw) if status_raw is not None else None
        status_int = None
        try:
            if status_raw is not None:
                status_int = int(status_raw)
        except Exception:
            status_int = None

        status_ok = False
        if status_str and status_str in allowed_statuses_str:
            status_ok = True
        if status_int is not None and status_int in allowed_statuses_int:
            status_ok = True

        if status_raw is not None and not status_ok:
            t_issues.append(f"Unexpected status code: {status_raw}")
            # Suggest closest valid statuses (list)
            suggested = sorted(list(allowed_statuses_str))[:5]
            fix_instructions.append({'test': t.get('name'), 'issue': 'status_mismatch', 'suggested_statuses': suggested})

        # headers check
        test_headers = {h.split(':')[0].strip() for h in (t.get('headers') or [])}
        missing_headers = required_headers - test_headers
        if missing_headers:
            t_issues.append(f"Missing required headers: {', '.join(missing_headers)}")
            fix_instructions.append({'test': t.get('name'), 'issue': 'missing_headers', 'headers': list(missing_headers)})

        # data type / response body check (best-effort): ensure keys exist in response schema
        resp_schema = None
        # Prefer using status_str to locate response if possible
        resp_obj = None
        if status_str and status_str in responses:
            resp_obj = responses.get(status_str)
        else:
            # fallback: pick first response
            for k, v in responses.items():
                resp_obj = v
                break

        if resp_obj:
            content = resp_obj.get('content', {}) if isinstance(resp_obj, dict) else {}
            if isinstance(content, dict):
                for mt, spec in content.items():
                    resp_schema = spec.get('schema')
                    break

        expected_body = expected.get('body')
        if expected_body and resp_schema and isinstance(resp_schema, dict):
            props = resp_schema.get('properties', {})
            if props and isinstance(expected_body, dict):
                missing_keys = [k for k in expected_body.keys() if k not in props]
                if missing_keys:
                    t_issues.append(f"Expected body has keys not in response schema: {missing_keys}")
                    fix_instructions.append({'test': t.get('name'), 'issue': 'body_keys_missing', 'missing_keys': missing_keys})

        details.append({'test': t.get('name'), 'issues': t_issues})
        issues.extend(t_issues)

    return {'valid': len(issues) == 0, 'issues': issues, 'details': details, 'fix_instructions': fix_instructions}

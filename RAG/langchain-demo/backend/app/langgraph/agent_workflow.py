from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from ..ingest.swagger_loader import ingest_multiple_swagger
from ..retrieval.retriever import EnsembleRetriever
from .evaluator import validate_tests_against_swagger


@dataclass
class GraphState:
    messages: List[Dict[str, Any]] = field(default_factory=list)
    retrieved_schema: Optional[List[Dict[str, Any]]] = None
    generated_tests: Optional[List[Dict[str, Any]]] = None
    eval_feedback: Optional[Dict[str, Any]] = None


def analyst_node(state: GraphState, user_query: str) -> Dict[str, Any]:
    # Very small heuristic extractor; in practice replace with an LLM call
    target = None
    for token in user_query.split():
        if token.startswith('/'):
            target = token
            break
    return {'target_path': target, 'query': user_query}


def retriever_node(state: GraphState, analyst_output: Dict[str, Any], retriever: EnsembleRetriever, top_k: int = 3):
    q = analyst_output.get('query')
    md_filter = None
    if analyst_output.get('target_path'):
        md_filter = {'path': {'$eq': analyst_output.get('target_path')}}

    results = retriever.retrieve(q, top_k=top_k, metadata_filter=md_filter)
    state.retrieved_schema = results
    return results


def generator_node(state: GraphState, llm_generate_fn=None, fix_instructions: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    # Draft tests for each retrieved schema. In real usage call an LLM to generate detailed tests.
    tests = []
    if not state.retrieved_schema:
        return tests

    fix_map = {}
    if fix_instructions:
        for f in fix_instructions:
            fix_map.setdefault(f.get('test'), []).append(f)

    for idx, item in enumerate(state.retrieved_schema):
        metadata = item.get('metadata', {}) or {}
        endpoint = metadata.get('path')
        method = metadata.get('method')
        # minimal placeholder test generation
        t_base = {
            'name': f"test_{idx}_functional",
            'endpoint': endpoint,
            'method': method,
            'headers': [],
            'body': None,
            'notes': [],
            'expected_result': {'status_code': 200}
        }

        # apply any suggested fixes: if status_mismatch suggestion exists, pick first suggested status
        for t in [t_base]:
            insts = fix_map.get(t['name'], [])
            for inst in insts:
                if inst.get('issue') == 'status_mismatch' and inst.get('suggested_statuses'):
                    # choose first suggested status as corrected expectation
                    try:
                        candidate = int(inst['suggested_statuses'][0])
                        t['expected_result']['status_code'] = candidate
                        t['notes'].append(f"Adjusted expected status to {candidate} per evaluator suggestion")
                    except Exception:
                        pass
                if inst.get('issue') == 'missing_headers':
                    for h in inst.get('headers', []):
                        t['headers'].append(h + ': <value>')
                        t['notes'].append(f"Added required header {h}")

        tests.append(t_base)
        tests.append({**t_base, 'name': f"test_{idx}_negative", 'expected_result': {'status_code': 400}})
        tests.append({**t_base, 'name': f"test_{idx}_data_validation", 'expected_result': {'status_code': 422}})

    state.generated_tests = tests
    return tests


def evaluator_node(state: GraphState) -> Dict[str, Any]:
    feedback = {'valid': True, 'issues': [], 'fix_instructions': []}
    if not state.generated_tests or not state.retrieved_schema:
        feedback['valid'] = False
        feedback['issues'].append('No tests or no schema to validate')
        state.eval_feedback = feedback
        return feedback

    # Evaluate each generated test against its corresponding retrieved schema (match by index)
    all_issues = []
    details = []
    for idx, schema_item in enumerate(state.retrieved_schema):
        tests_for_schema = [t for t in state.generated_tests if t.get('endpoint') == schema_item.get('metadata', {}).get('path')]
        if not tests_for_schema:
            continue
        # Provide the actual operation responses object to the validator when possible
        # schema_item may store responses in the document or metadata depending on indexing
        responses_obj = {}
        if isinstance(schema_item.get('document'), str):
            # document is JSON string stored earlier; try to parse
            try:
                import json as _json
                doc_json = _json.loads(schema_item.get('document'))
                responses_obj = doc_json.get('responses', {})
            except Exception:
                responses_obj = schema_item.get('metadata', {}).get('responses', {}) or {}
        else:
            responses_obj = schema_item.get('metadata', {}).get('responses', {}) or {}

        r = validate_tests_against_swagger(tests_for_schema, {'responses': responses_obj, 'parameters': schema_item.get('metadata', {}).get('parameters', [])})
        if not r.get('valid'):
            all_issues.extend(r.get('issues', []))
            details.append(r.get('details'))
            if r.get('fix_instructions'):
                feedback['fix_instructions'].extend(r.get('fix_instructions'))

    feedback['valid'] = len(all_issues) == 0
    feedback['issues'] = all_issues
    feedback['details'] = details
    feedback['fix_instructions'] = feedback.get('fix_instructions', [])
    state.eval_feedback = feedback
    return feedback


def run_workflow(user_query: str, swagger_files: List[str], chroma_persist: str, max_iters: int = 3):
    """Orchestrate the Analyst -> Retriever -> Generator -> Evaluator loop with self-correction.

    Returns the final GraphState.
    """
    state = GraphState()

    # ingest all swagger sources
    chunks = ingest_multiple_swagger(swagger_files)

    retriever = EnsembleRetriever(persist_directory=chroma_persist)
    retriever.index(chunks)

    analyst_output = analyst_node(state, user_query)
    retriever_node(state, analyst_output, retriever, top_k=5)

    iteration = 0
    while iteration < max_iters:
        generator_node(state, fix_instructions=None)
        feedback = evaluator_node(state)
        if feedback.get('valid'):
            break
        # otherwise use evaluator's fix_instructions to guide the generator
        fix_instr = feedback.get('fix_instructions') or []
        state.messages.append({'role': 'system', 'content': 'Applying fixes: ' + str(fix_instr)})
        # regenerate tests using fix instructions
        generator_node(state, fix_instructions=fix_instr)
        iteration += 1

    return state

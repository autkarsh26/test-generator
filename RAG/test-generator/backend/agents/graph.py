"""
Multi-Agent Test Generation System (LangGraph)
===============================================
Agent pipeline:

  User Query
      |
  [1. QUERY CHECKER]     Is the query clear? Identify ambiguity.
      | ambiguous -> ASK USER
      | clear
  [2. SEMANTIC ANALYZER] Extract: intent, mode, endpoint hints, test type, HTTP method
      |
  [3. RAG RETRIEVER]     Fetch relevant endpoints with reranking
      |
  [4. CONTEXT CHECKER]   Is retrieved context sufficient & correct?
      | insufficient -> retry retrieval
      | sufficient
      |-- query_mode == list_endpoints --> [4b. ENDPOINT LISTER] --> END
      |-- query_mode == generate_tests
  [5. TEST GENERATOR]    Generate structured test cases
      |
  [6. EVALUATOR]         Evaluate completeness, correctness, no hallucination
      | issues -> [7. SELF-CORRECTOR] -> fix
      |
  [8. RESPONDER]         Format final response for user
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional, TypedDict
from enum import Enum

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END

from config.settings import settings
from rag.swagger_pipeline import swagger_rag

logger = logging.getLogger(__name__)


# ==============================================================================
# STATE
# ==============================================================================

class AgentStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class GraphState(TypedDict):
    # Input
    user_query: str
    session_id: str
    chat_history: List[Dict[str, str]]

    # Query analysis
    is_clear: bool
    clarification_question: Optional[str]
    query_intent: Optional[str]
    query_keywords: Optional[List[str]]
    detected_method: Optional[str]
    detected_test_types: Optional[List[str]]
    query_mode: Optional[str]       # "generate_tests" | "list_endpoints"
    source_filter: Optional[str]    # source name filter from user prompt
    requested_count: int            # how many test cases user asked for (default 10)

    # RAG
    retrieved_docs: Optional[List[Dict[str, Any]]]
    context_sufficient: bool
    retrieval_attempts: int

    # Generation
    raw_test_cases: Optional[str]
    test_cases: Optional[List[Dict[str, Any]]]
    generation_issues: Optional[List[str]]

    # Self-correction
    correction_attempts: int
    corrected: bool

    # Output
    final_response: Optional[str]
    agent_trace: List[Dict[str, str]]
    sources: List[Dict[str, Any]]
    error: Optional[str]


def init_state(user_query: str, session_id: str, chat_history: List) -> GraphState:
    return GraphState(
        user_query=user_query,
        session_id=session_id,
        chat_history=chat_history,
        is_clear=False,
        clarification_question=None,
        query_intent=None,
        query_keywords=None,
        detected_method=None,
        detected_test_types=None,
        query_mode="generate_tests",
        source_filter=None,
        requested_count=10,
        retrieved_docs=None,
        context_sufficient=False,
        retrieval_attempts=0,
        raw_test_cases=None,
        test_cases=None,
        generation_issues=None,
        correction_attempts=0,
        corrected=False,
        final_response=None,
        agent_trace=[],
        sources=[],
        error=None,
    )


# ==============================================================================
# LLM HELPERS
# ==============================================================================

def get_llm(temperature: float = 0.0) -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.OPENAI_MODEL,
        temperature=temperature,
        api_key=settings.OPENAI_API_KEY,
    )


def parse_json_response(text: str) -> dict:
    """
    Safely parse an LLM response that may be wrapped in markdown code fences.
    Handles:  ```json ... ```  or  ``` ... ```  or plain JSON.
    """
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        lines = lines[1:]                                      # drop opening fence line
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]                                 # drop closing fence line
        text = "\n".join(lines).strip()
    return json.loads(text)


def parse_json_array(text: str) -> list:
    """Parse LLM response as JSON array. Strips fences and attempts repair on truncation."""
    text = text.strip()

    # Strip markdown fences
    if text.startswith("```"):
        lines = text.splitlines()
        lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    # Try clean parse first
    try:
        result = json.loads(text)
        return result if isinstance(result, list) else [result]
    except json.JSONDecodeError:
        pass

    # Attempt repair: truncated JSON — find last complete object and close the array
    try:
        # Find the last complete test case by locating last }
        last_brace = text.rfind("}")
        if last_brace != -1:
            repaired = text[:last_brace + 1] + "\n]"
            # Remove any trailing comma before the closing bracket
            repaired = repaired.replace(",\n]", "\n]").replace(", ]", "]")
            result = json.loads(repaired)
            logger.warning(f"[parse_json_array] Repaired truncated JSON, got {len(result)} items")
            return result if isinstance(result, list) else [result]
    except json.JSONDecodeError:
        pass

    # Last resort: extract individual objects with a simple scan
    try:
        objects = []
        depth = 0
        start = None
        for i, ch in enumerate(text):
            if ch == "{":
                if depth == 0:
                    start = i
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0 and start is not None:
                    obj_str = text[start:i + 1]
                    try:
                        objects.append(json.loads(obj_str))
                    except json.JSONDecodeError:
                        pass
                    start = None
        if objects:
            logger.warning(f"[parse_json_array] Extracted {len(objects)} objects via scan")
            return objects
    except Exception:
        pass

    raise json.JSONDecodeError("Could not parse or repair JSON array", text, 0)

def trace(state: GraphState, agent: str, status: str, detail: str = "") -> GraphState:
    state["agent_trace"].append({"agent": agent, "status": status, "detail": detail})
    return state


# ==============================================================================
# AGENT 1 — QUERY CHECKER
# ==============================================================================

QUERY_CHECKER_PROMPT = """You are a query analysis agent for an API Test Case Generator system.

Your job: Determine if the user's query is clear enough to act on.

A query is CLEAR if it:
- Asks to generate/create test cases for any API or endpoint
- Asks to LIST, SHOW, or RETURN available endpoints or APIs
- Asks about what APIs/endpoints are available in a source
- References any API resource, operation, or source name
- Is a follow-up question in an ongoing conversation

A query is UNCLEAR if:
- It's completely vague with zero context ("do something", "help me")
- It's entirely off-topic (not related to APIs or testing at all)
- It's just a greeting with no intent ("hello", "hi")

Respond ONLY as a raw JSON object with NO markdown, NO code fences, NO extra text:
{"is_clear": true, "clarification_question": null, "reason": "brief reason"}
"""


def query_checker_node(state: GraphState) -> GraphState:
    trace(state, "Query Checker", "running", "Analyzing query clarity...")
    llm = get_llm()

    history_text = "\n".join([
        f"{m['role'].upper()}: {m['content']}"
        for m in (state["chat_history"] or [])[-4:]
    ])

    messages = [
        SystemMessage(content=QUERY_CHECKER_PROMPT),
        HumanMessage(content=f"""
Context from chat history:
{history_text if history_text else "(no prior context)"}

Current query: {state['user_query']}
""")
    ]

    try:
        response = llm.invoke(messages)
        result = parse_json_response(response.content)
        state["is_clear"] = result.get("is_clear", False)
        state["clarification_question"] = result.get("clarification_question")
        trace(state, "Query Checker", "done",
              f"Clear: {state['is_clear']}. {result.get('reason', '')}")
    except Exception as e:
        logger.error(f"QueryChecker failed: {e}")
        state["is_clear"] = True  # fail-open so pipeline continues
        trace(state, "Query Checker", "failed", str(e))

    return state


# ==============================================================================
# AGENT 2 — SEMANTIC ANALYZER
# ==============================================================================

SEMANTIC_ANALYZER_PROMPT = """You are a semantic analysis agent for an API Test Case Generator.

Extract structured intent from the user's query.

Respond ONLY as a raw JSON object with NO markdown, NO code fences, NO extra text:
{
  "intent": "brief description of what user wants",
  "query_mode": "list_endpoints OR generate_tests",
  "keywords": ["list", "of", "search", "terms"],
  "http_method": "GET|POST|PUT|PATCH|DELETE|null",
  "test_types": ["positive", "negative", "edge", "security", "contract", "performance"],
  "endpoint_hints": ["user", "login", "auth"],
  "resource": "the main resource/entity being tested",
  "source_filter": "source name if mentioned e.g. petstore, else null",
  "requested_count": 10
}

Rules:
- query_mode = "list_endpoints" if user asks to list/show/return/display/get all endpoints or APIs
- query_mode = "generate_tests" if user asks to generate/create/make test cases
- keywords: useful terms for semantic search over API docs
- test_types: if user says "all" include all 6 types; default to ["positive","negative"]
- http_method: null if not mentioned
- source_filter: extract if user says "from petstore" or "source = petstore" or "in petstore"
- requested_count: extract the number if user says "generate 50" or "create 20 test cases"; default 10
"""


def semantic_analyzer_node(state: GraphState) -> GraphState:
    trace(state, "Semantic Analyzer", "running", "Extracting query semantics...")
    llm = get_llm()

    history_text = "\n".join([
        f"{m['role'].upper()}: {m['content']}"
        for m in (state["chat_history"] or [])[-4:]
    ])

    messages = [
        SystemMessage(content=SEMANTIC_ANALYZER_PROMPT),
        HumanMessage(content=f"""
Chat history:
{history_text if history_text else "(none)"}

Query: {state['user_query']}
""")
    ]

    try:
        response = llm.invoke(messages)
        result = parse_json_response(response.content)
        state["query_intent"] = result.get("intent", state["user_query"])
        state["query_keywords"] = result.get("keywords", [])
        state["detected_method"] = result.get("http_method")
        state["detected_test_types"] = result.get("test_types", ["positive", "negative"])
        state["query_mode"] = result.get("query_mode", "generate_tests")
        state["source_filter"] = result.get("source_filter")
        state["requested_count"] = int(result.get("requested_count") or 10)
        trace(state, "Semantic Analyzer", "done",
              f"Mode: {state['query_mode']}, Count: {state['requested_count']}, Intent: {state['query_intent']}")
    except Exception as e:
        logger.error(f"SemanticAnalyzer failed: {e}")
        state["query_keywords"] = state["user_query"].split()
        state["detected_test_types"] = ["positive", "negative"]
        state["query_mode"] = "generate_tests"
        state["source_filter"] = None
        state["requested_count"] = 10
        trace(state, "Semantic Analyzer", "failed", str(e))

    return state


# ==============================================================================
# AGENT 3 — RAG RETRIEVER
# ==============================================================================

def rag_retriever_node(state: GraphState) -> GraphState:
    trace(state, "RAG Retriever", "running", "Searching knowledge base...")
    attempt = state["retrieval_attempts"] + 1
    state["retrieval_attempts"] = attempt

    keywords = state.get("query_keywords") or []
    intent = state.get("query_intent") or state["user_query"]

    # For list_endpoints mode use a broad query to pull more results
    if state.get("query_mode") == "list_endpoints":
        source = state.get("source_filter") or ""
        search_query = f"all endpoints {source}".strip()
    else:
        search_query = f"{intent} {' '.join(keywords)}"

    try:
        docs = swagger_rag.search(
            query=search_query,
            top_k=settings.TOP_K_RETRIEVAL,
            rerank=(state.get("query_mode") != "list_endpoints"),
        )
        state["retrieved_docs"] = docs
        state["sources"] = [
            {
                "path": d["metadata"].get("path", ""),
                "method": d["metadata"].get("method", ""),
                "api_title": d["metadata"].get("api_title", ""),
                "relevance": d.get("rerank_score", d.get("relevance_score", 0)),
                "operation_id": d["metadata"].get("operation_id", ""),
            }
            for d in docs[:5]
        ]
        trace(state, "RAG Retriever", "done",
              f"Retrieved {len(docs)} chunks (attempt {attempt})")
    except Exception as e:
        logger.error(f"RAGRetriever failed: {e}")
        state["retrieved_docs"] = []
        state["sources"] = []
        trace(state, "RAG Retriever", "failed", str(e))

    return state


# ==============================================================================
# AGENT 4 — CONTEXT CHECKER
# ==============================================================================

CONTEXT_CHECKER_PROMPT = """You are a context quality checker for an API test generation system.

Given the user intent and retrieved API docs, determine if context is sufficient.

For listing endpoints: sufficient = at least 1 endpoint found.
For generating tests: sufficient = endpoint + method + some schema info found.

Respond ONLY as a raw JSON object, no markdown, no code fences, no extra text:
{"sufficient": true, "confidence": 0.9, "reason": "brief", "reformulated_query": null}
"""


def context_checker_node(state: GraphState) -> GraphState:
    trace(state, "Context Checker", "running", "Evaluating retrieved context quality...")
    llm = get_llm()

    docs = state.get("retrieved_docs") or []
    if not docs:
        state["context_sufficient"] = False
        trace(state, "Context Checker", "done", "No documents retrieved")
        return state

    # For list_endpoints, any retrieved docs are sufficient
    if state.get("query_mode") == "list_endpoints":
        state["context_sufficient"] = True
        trace(state, "Context Checker", "done", "List mode - context sufficient")
        return state

    context_preview = "\n\n---\n\n".join([
        f"[Score: {d.get('rerank_score', 0):.2f}]\n{d['content'][:400]}"
        for d in docs[:4]
    ])

    messages = [
        SystemMessage(content=CONTEXT_CHECKER_PROMPT),
        HumanMessage(content=f"""
User intent: {state.get('query_intent', state['user_query'])}
Test types requested: {state.get('detected_test_types', [])}

Retrieved context:
{context_preview}
""")
    ]

    try:
        response = llm.invoke(messages)
        result = parse_json_response(response.content)
        state["context_sufficient"] = result.get("sufficient", False)
        confidence = result.get("confidence", 0)
        reformulated = result.get("reformulated_query")

        if not state["context_sufficient"] and reformulated:
            state["query_keywords"] = reformulated.split()
            state["query_intent"] = reformulated

        trace(state, "Context Checker", "done",
              f"Sufficient: {state['context_sufficient']}, confidence: {confidence:.2f}")
    except Exception as e:
        logger.error(f"ContextChecker failed: {e}")
        state["context_sufficient"] = len(docs) > 0  # fail-open
        trace(state, "Context Checker", "failed", str(e))

    return state


# ==============================================================================
# AGENT 4b — ENDPOINT LISTER  (list_endpoints mode only)
# ==============================================================================

def list_endpoints_node(state: GraphState) -> GraphState:
    """Returns a clean grouped list of all retrieved endpoints — no test cases generated."""
    trace(state, "Endpoint Lister", "running", "Compiling endpoint list...")
    docs = state.get("retrieved_docs") or []

    if not docs:
        state["final_response"] = (
            "No endpoints found. Please ensure you have ingested a Swagger spec first "
            "via the **Ingest API Spec** button in the sidebar, then try again."
        )
        trace(state, "Endpoint Lister", "done", "No docs found")
        return state

    # Deduplicate by method + path
    seen: set = set()
    endpoints = []
    for doc in docs:
        meta = doc.get("metadata", {})
        method = meta.get("method", "")
        path = meta.get("path", "")
        key = f"{method}:{path}"
        if key not in seen and method and path:
            seen.add(key)
            endpoints.append({
                "method": method,
                "path": path,
                "operation_id": meta.get("operation_id", ""),
                "api_title": meta.get("api_title", ""),
                "tags": meta.get("tags", "[]"),
                "has_request_body": meta.get("has_request_body", False),
                "deprecated": meta.get("deprecated", False),
            })

    # Group by first tag
    tag_groups: Dict[str, list] = {}
    for ep in endpoints:
        try:
            tags = json.loads(ep["tags"]) if isinstance(ep["tags"], str) else ep["tags"]
        except Exception:
            tags = []
        tag = tags[0] if tags else "General"
        tag_groups.setdefault(tag, []).append(ep)

    api_title = endpoints[0]["api_title"] if endpoints else "API"
    lines = [
        f"### Available Endpoints — {api_title}",
        "",
        f"Found **{len(endpoints)} endpoints** across **{len(tag_groups)} tag group(s)**:",
        "",
    ]

    METHOD_EMOJI = {
        "GET": "🟢", "POST": "🔵", "PUT": "🟡",
        "PATCH": "🟠", "DELETE": "🔴"
    }

    for tag, eps in tag_groups.items():
        lines.append(f"**{tag}**")
        for ep in eps:
            emoji = METHOD_EMOJI.get(ep["method"], "⚪")
            dep = " ~~(deprecated)~~" if ep["deprecated"] else ""
            body = " *(has request body)*" if ep["has_request_body"] else ""
            lines.append(f"- {emoji} `{ep['method']}` `{ep['path']}`{body}{dep}")
        lines.append("")

    lines += [
        "---",
        "💡 **Ask me to generate test cases for any of these endpoints!**",
        "",
        "Example: *Generate positive and negative test cases for POST /pet*",
    ]

    state["final_response"] = "\n".join(lines)
    state["test_cases"] = None
    trace(state, "Endpoint Lister", "done", f"Listed {len(endpoints)} endpoints")
    return state


# ==============================================================================
# AGENT 5 — TEST GENERATOR
# ==============================================================================

TEST_GENERATOR_SYSTEM = """You are an expert API Test Case Generator.
You generate comprehensive, realistic, and immediately usable test cases based ONLY on the API documentation provided.

STRICT RULES:
1. NEVER invent endpoints, fields, or schemas not present in the documentation
2. Use EXACT endpoint paths and HTTP methods from the docs
3. For request bodies, use ONLY fields defined in the schema
4. Every test case must have a clear, actionable assertion
5. Generate ONLY the test types explicitly requested
6. YOU MUST generate EXACTLY the number of test cases requested — not fewer, not more
7. Distribute test cases evenly across the requested test types
8. Each test case must be unique — vary the scenarios, inputs, edge conditions

Output ONLY a valid JSON array — no markdown, no code fences, no preamble, no extra text:
[
  {
    "id": "TC-001",
    "title": "Short descriptive title",
    "type": "positive|negative|edge|security|contract|performance",
    "endpoint": "/exact/path/{param}",
    "method": "GET|POST|PUT|PATCH|DELETE",
    "description": "What this test validates",
    "preconditions": ["list of prerequisites"],
    "request": {
      "headers": {"Content-Type": "application/json", "Authorization": "Bearer <token>"},
      "path_params": {"id": "123"},
      "query_params": {"page": "1"},
      "body": {}
    },
    "expected_response": {
      "status_code": 200,
      "schema_validation": true,
      "body_contains": {"key": "expected_value"}
    },
    "assertions": ["Response status is 200", "Response body contains id field"],
    "tags": ["api", "endpoint-name", "test-type"]
  }
]
"""


def _build_distribution(test_types: list, total: int) -> dict:
    """Distribute total test cases evenly across requested types."""
    if not test_types:
        test_types = ["positive", "negative", "edge"]
    base = total // len(test_types)
    remainder = total % len(test_types)
    dist = {t: base for t in test_types}
    for i in range(remainder):
        dist[test_types[i]] += 1
    return dist


def _generate_batch(
    llm: ChatOpenAI,
    context: str,
    user_query: str,
    intent: str,
    test_types: list,
    count: int,
    batch_num: int,
    start_id: int,
    history_context: str,
) -> list:
    """Generate one batch of test cases."""
    dist = _build_distribution(test_types, count)
    dist_str = ", ".join([f"{v} {k}" for k, v in dist.items()])

    messages = [
        SystemMessage(content=TEST_GENERATOR_SYSTEM),
        HumanMessage(content=f"""
{history_context}

User request: {user_query}
Intent: {intent}

REQUIRED: Generate EXACTLY {count} test cases (batch {batch_num}).
Distribution: {dist_str}
Start IDs from TC-{start_id:03d}

Test types to cover: {", ".join(test_types)}

API Documentation (use ONLY this):
{context}

YOU MUST output EXACTLY {count} objects in the JSON array. No fewer. No more.
Make each test case unique — vary inputs, boundary values, error conditions, headers, payloads.
""")
    ]
    response = llm.invoke(messages)
    return parse_json_array(response.content)


def test_generator_node(state: GraphState) -> GraphState:
    requested = state.get("requested_count") or 10
    trace(state, "Test Generator", "running",
          f"Generating {requested} test cases...")

    # Higher max_tokens — each TC is ~300 tokens, add buffer
    llm = ChatOpenAI(
        model=settings.OPENAI_MODEL,
        temperature=0.2,
        api_key=settings.OPENAI_API_KEY,
        max_tokens=16000,
    )

    docs = state.get("retrieved_docs") or []
    context = "\n\n===\n\n".join([d["content"] for d in docs[:4]])
    test_types = state.get("detected_test_types") or ["positive", "negative"]

    history_context = ""
    if state.get("chat_history"):
        last_msgs = state["chat_history"][-4:]
        history_context = "Recent conversation:\n" + "\n".join([
            f"{m['role']}: {m['content']}" for m in last_msgs
        ])

    # Smaller batch size = less tokens per call = no truncation
    BATCH_SIZE = 15
    all_test_cases: list = []

    try:
        remaining = requested
        batch_num = 1
        start_id = 1

        while remaining > 0:
            batch_count = min(BATCH_SIZE, remaining)
            logger.info(f"[TestGenerator] Batch {batch_num}: generating {batch_count} TCs")

            batch = _generate_batch(
                llm=llm,
                context=context,
                user_query=state["user_query"],
                intent=state.get("query_intent", ""),
                test_types=test_types,
                count=batch_count,
                batch_num=batch_num,
                start_id=start_id,
                history_context=history_context,
            )

            if not batch:
                logger.warning(f"[TestGenerator] Batch {batch_num} returned empty, stopping")
                break

            all_test_cases.extend(batch)
            remaining -= len(batch)
            start_id += len(batch)
            batch_num += 1

        # Re-sequence IDs cleanly
        for i, tc in enumerate(all_test_cases, 1):
            tc["id"] = f"TC-{i:03d}"

        state["test_cases"] = all_test_cases
        state["raw_test_cases"] = ""
        trace(state, "Test Generator", "done",
              f"Generated {len(all_test_cases)} test cases (requested {requested})")

    except json.JSONDecodeError as e:
        logger.error(f"TestGenerator JSON parse failed: {e}")
        state["test_cases"] = []
        state["generation_issues"] = [f"JSON parse error: {str(e)}"]
        trace(state, "Test Generator", "failed", "JSON parse error")
    except Exception as e:
        logger.error(f"TestGenerator failed: {e}")
        state["test_cases"] = []
        state["generation_issues"] = [str(e)]
        trace(state, "Test Generator", "failed", str(e))

    return state

# ==============================================================================
# AGENT 6 — EVALUATOR
# ==============================================================================

EVALUATOR_PROMPT = """You are a test case quality evaluator for API testing.

Check the generated test cases against the source API documentation.

Evaluate for:
1. HALLUCINATION: Are all endpoints/fields from the actual docs?
2. COMPLETENESS: Are all requested test types covered?
3. CORRECTNESS: Are HTTP methods, status codes, schemas accurate?
4. USABILITY: Can these be directly used as test inputs?

Respond ONLY as a raw JSON object, no markdown, no code fences, no extra text:
{"passed": true, "score": 0.9, "issues": [], "corrections_needed": []}
"""


def evaluator_node(state: GraphState) -> GraphState:
    trace(state, "Evaluator", "running", "Evaluating test case quality...")
    llm = get_llm()

    test_cases = state.get("test_cases") or []
    if not test_cases:
        state["generation_issues"] = ["No test cases were generated"]
        trace(state, "Evaluator", "done", "No test cases to evaluate")
        return state

    docs = state.get("retrieved_docs") or []
    context_summary = "\n".join([d["content"][:300] for d in docs[:3]])
    tc_json = json.dumps(test_cases[:5], indent=2)[:3000]

    messages = [
        SystemMessage(content=EVALUATOR_PROMPT),
        HumanMessage(content=f"""
Source API docs (ground truth):
{context_summary}

Generated test cases:
{tc_json}

Requested test types: {state.get('detected_test_types', [])}
""")
    ]

    try:
        response = llm.invoke(messages)
        result = parse_json_response(response.content)
        passed = result.get("passed", True)
        score = result.get("score", 1.0)
        issues = result.get("issues", [])

        state["generation_issues"] = issues if not passed else []
        trace(state, "Evaluator", "done",
              f"Passed: {passed}, Score: {score:.2f}, Issues: {len(issues)}")
    except Exception as e:
        logger.error(f"Evaluator failed: {e}")
        state["generation_issues"] = []
        trace(state, "Evaluator", "failed", str(e))

    return state


# ==============================================================================
# AGENT 7 — SELF-CORRECTOR
# ==============================================================================

SELF_CORRECTOR_PROMPT = """You are a test case correction agent.

You receive test cases with identified issues and API documentation.
Fix ONLY the identified issues. Do not change correct parts.

Respond ONLY with the corrected test cases as a valid JSON array, no markdown, no code fences.
"""


def self_corrector_node(state: GraphState) -> GraphState:
    trace(state, "Self-Corrector", "running", "Correcting test case issues...")
    llm = get_llm(temperature=0.0)

    issues = state.get("generation_issues") or []
    test_cases = state.get("test_cases") or []

    if not issues or not test_cases:
        state["corrected"] = True
        trace(state, "Self-Corrector", "done", "Nothing to correct")
        return state

    docs = state.get("retrieved_docs") or []
    context = "\n\n".join([d["content"] for d in docs[:3]])

    messages = [
        SystemMessage(content=SELF_CORRECTOR_PROMPT),
        HumanMessage(content=f"""
Issues found:
{json.dumps(issues, indent=2)}

API documentation (ground truth):
{context[:2000]}

Current test cases to fix:
{json.dumps(test_cases, indent=2)[:3000]}
""")
    ]

    try:
        response = llm.invoke(messages)
        corrected = parse_json_array(response.content)
        state["test_cases"] = corrected
        state["corrected"] = True
        state["correction_attempts"] = state["correction_attempts"] + 1
        trace(state, "Self-Corrector", "done", f"Corrected {len(corrected)} test cases")
    except Exception as e:
        logger.error(f"SelfCorrector failed: {e}")
        state["corrected"] = True  # proceed anyway
        trace(state, "Self-Corrector", "failed", str(e))

    return state


# ==============================================================================
# AGENT 8 — RESPONDER
# ==============================================================================

RESPONDER_PROMPT = """You are the final response formatter for an API Test Case Generator.

Format the test cases into a clear, user-friendly response.
Include:
1. A brief summary of what was generated
2. Mention the endpoints covered and test types generated
3. Any important notes about coverage or gaps

Be concise. End with an invitation for the user to ask for more or modifications.
"""


def responder_node(state: GraphState) -> GraphState:
    trace(state, "Responder", "running", "Formatting final response...")
    llm = get_llm(temperature=0.3)

    test_cases = state.get("test_cases") or []
    sources = state.get("sources") or []

    endpoints_covered = list(set([
        f"{tc.get('method', '')} {tc.get('endpoint', '')}"
        for tc in test_cases
    ]))

    test_type_counts: Dict[str, int] = {}
    for tc in test_cases:
        t = tc.get("type", "unknown")
        test_type_counts[t] = test_type_counts.get(t, 0) + 1

    messages = [
        SystemMessage(content=RESPONDER_PROMPT),
        HumanMessage(content=f"""
User query: {state['user_query']}
Endpoints covered: {endpoints_covered}
Test types generated: {test_type_counts}
Number of test cases: {len(test_cases)}
Sources consulted: {[s.get('api_title', '') for s in sources[:3]]}
""")
    ]

    try:
        response = llm.invoke(messages)
        state["final_response"] = response.content
        trace(state, "Responder", "done", f"Response ready ({len(test_cases)} test cases)")
    except Exception as e:
        logger.error(f"Responder failed: {e}")
        state["final_response"] = (
            f"Generated {len(test_cases)} test cases for: {state['user_query']}"
        )
        trace(state, "Responder", "failed", str(e))

    return state


def clarification_responder_node(state: GraphState) -> GraphState:
    cq = state.get("clarification_question", "Could you please clarify your request?")
    state["final_response"] = cq
    trace(state, "Responder", "done", "Returned clarification question")
    return state


def no_context_responder_node(state: GraphState) -> GraphState:
    state["final_response"] = (
        "I couldn't find relevant API documentation for your request. "
        "Please ensure you have uploaded a Swagger/OpenAPI specification via the "
        "**Ingest API Spec** button in the sidebar, then try again!"
    )
    trace(state, "Responder", "done", "No context found")
    return state


# ==============================================================================
# ROUTING FUNCTIONS
# ==============================================================================

def route_after_query_check(state: GraphState) -> str:
    if not state.get("is_clear"):
        return "clarification"
    return "semantic_analyzer"


def route_after_context_check(state: GraphState) -> str:
    if not state.get("context_sufficient"):
        if state.get("retrieval_attempts", 0) < 2:
            return "rag_retriever"   # retry with reformulated query
        return "no_context"
    # Branch on what the user actually asked for
    if state.get("query_mode") == "list_endpoints":
        return "list_endpoints"
    return "test_generator"


def route_after_evaluation(state: GraphState) -> str:
    issues = state.get("generation_issues") or []
    correction_attempts = state.get("correction_attempts", 0)
    if issues and correction_attempts < 2:
        return "self_corrector"
    return "responder"


# ==============================================================================
# GRAPH CONSTRUCTION
# ==============================================================================

def build_agent_graph() -> Any:
    workflow = StateGraph(GraphState)

    # Register all nodes
    workflow.add_node("query_checker",          query_checker_node)
    workflow.add_node("semantic_analyzer",      semantic_analyzer_node)
    workflow.add_node("rag_retriever",          rag_retriever_node)
    workflow.add_node("context_checker",        context_checker_node)
    workflow.add_node("list_endpoints",         list_endpoints_node)
    workflow.add_node("test_generator",         test_generator_node)
    workflow.add_node("evaluator",              evaluator_node)
    workflow.add_node("self_corrector",         self_corrector_node)
    workflow.add_node("responder",              responder_node)
    workflow.add_node("clarification_responder", clarification_responder_node)
    workflow.add_node("no_context_responder",   no_context_responder_node)

    # Entry
    workflow.set_entry_point("query_checker")

    # Edges
    workflow.add_conditional_edges(
        "query_checker",
        route_after_query_check,
        {
            "clarification":     "clarification_responder",
            "semantic_analyzer": "semantic_analyzer",
        }
    )
    workflow.add_edge("clarification_responder", END)

    workflow.add_edge("semantic_analyzer", "rag_retriever")
    workflow.add_edge("rag_retriever",     "context_checker")

    workflow.add_conditional_edges(
        "context_checker",
        route_after_context_check,
        {
            "rag_retriever":  "rag_retriever",
            "no_context":     "no_context_responder",
            "list_endpoints": "list_endpoints",
            "test_generator": "test_generator",
        }
    )
    workflow.add_edge("list_endpoints",       END)
    workflow.add_edge("no_context_responder", END)

    workflow.add_edge("test_generator", "evaluator")
    workflow.add_conditional_edges(
        "evaluator",
        route_after_evaluation,
        {
            "self_corrector": "self_corrector",
            "responder":      "responder",
        }
    )
    workflow.add_edge("self_corrector", "responder")
    workflow.add_edge("responder", END)

    return workflow.compile()


# Singleton — compiled once at import time
agent_graph = build_agent_graph()


# ==============================================================================
# PUBLIC INTERFACE
# ==============================================================================

async def run_agent_pipeline(
    user_query: str,
    session_id: str,
    chat_history: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Run the full multi-agent pipeline and return a structured result."""
    state = init_state(user_query, session_id, chat_history)

    try:
        final_state = await agent_graph.ainvoke(state)
    except Exception as e:
        logger.error(f"Agent pipeline failed: {e}")
        final_state = {
            **state,
            "final_response": "I encountered an error processing your request. Please try again.",
            "agent_trace": [{"agent": "System", "status": "failed", "detail": str(e)}],
        }

    return {
        "message":                final_state.get("final_response", ""),
        "agent_trace":            final_state.get("agent_trace", []),
        "sources":                final_state.get("sources", []),
        "test_cases":             final_state.get("test_cases"),
        "clarification_needed":   not final_state.get("is_clear", True)
                                  and not final_state.get("test_cases"),
        "clarification_question": final_state.get("clarification_question"),
    }
# """Chat routes."""

# from fastapi import APIRouter, Depends, HTTPException, status
# from typing import Optional

# from app.domain.models.user import User
# from app.domain.models.session import SessionCreate, MessageCreate
# from app.domain.models.testcase import TestCaseGenerationRequest
# from app.domain.services.session_service import SessionService
# from app.domain.services.testcase_service import TestCaseService
# from app.api.dependencies import get_current_user

# router = APIRouter(prefix="/chat", tags=["Chat"])


# # -----------------------------------------
# # TEMP AUTH BYPASS FOR POC
# # -----------------------------------------
# async def get_demo_user():
#     return User(
#         id="demo-user",
#         email="demo@test.com",
#         username="demo",
#         full_name="Demo User",
#         role="user",
#         is_active=True
#     )


# # -----------------------------------------
# # CHAT SESSION APIs
# # -----------------------------------------

# @router.post("/sessions", status_code=status.HTTP_201_CREATED)
# async def create_session(
#     session_data: SessionCreate,
#     current_user: User = Depends(get_demo_user)
# ):
#     session_service = SessionService()
#     return await session_service.create_session(current_user.id, session_data)


# @router.get("/sessions")
# async def get_sessions(
#     page: int = 1,
#     page_size: int = 20,
#     current_user: User = Depends(get_demo_user)
# ):
#     session_service = SessionService()
#     sessions = await session_service.get_user_sessions(
#         current_user.id, page, page_size
#     )

#     return {
#         "items": sessions,
#         "total": len(sessions),
#         "page": page,
#         "page_size": page_size
#     }


# @router.get("/sessions/{session_id}")
# async def get_session(
#     session_id: str,
#     current_user: User = Depends(get_demo_user)
# ):
#     session_service = SessionService()
#     session = await session_service.get_session(session_id)

#     if not session:
#         raise HTTPException(
#             status_code=404,
#             detail="Session not found"
#         )

#     return session


# @router.delete("/sessions/{session_id}")
# async def delete_session(
#     session_id: str,
#     current_user: User = Depends(get_demo_user)
# ):
#     session_service = SessionService()
#     success = await session_service.delete_session(session_id)

#     if not success:
#         raise HTTPException(
#             status_code=404,
#             detail="Session not found"
#         )

#     return {"message": "Session deleted successfully"}


# @router.post("/sessions/{session_id}/messages")
# async def add_message(
#     session_id: str,
#     message_data: MessageCreate,
#     current_user: User = Depends(get_demo_user)
# ):
#     session_service = SessionService()
#     return await session_service.add_message(session_id, message_data)


# @router.get("/sessions/{session_id}/messages")
# async def get_messages(
#     session_id: str,
#     current_user: User = Depends(get_demo_user)
# ):
#     session_service = SessionService()
#     messages = await session_service.get_session_messages(session_id)

#     return {"items": messages}


# # -----------------------------------------
# # GENERATE TEST CASES
# # -----------------------------------------

# @router.post("/generate")
# async def generate_test_cases(
#     request: TestCaseGenerationRequest,
#     current_user: User = Depends(get_demo_user)
# ):
#     testcase_service = TestCaseService()
#     test_cases = await testcase_service.generate_test_cases(request)

#     return {"items": test_cases}


import json
import re
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter
from pydantic import BaseModel

from app.infrastructure.embeddings.minilm_embedder import MiniLMEmbedder
from app.infrastructure.vectorstores.chroma_store import ChromaVectorStore
from app.infrastructure.llm.ollama_provider import OllamaProvider

router = APIRouter(prefix="/api", tags=["Chat"])
# router = APIRouter()

embedder = MiniLMEmbedder()
store = ChromaVectorStore(collection_name="documents")
llm = OllamaProvider()


# ============================================
# Session & Conversation Management (In-Memory)
# ============================================

class ConversationManager:
    """Manages conversation history for multi-turn interactions."""
    
    def __init__(self):
        # session_id -> list of messages
        self.conversations: Dict[str, List[Dict[str, str]]] = {}
        # session_id -> last mentioned API name
        self.api_context: Dict[str, str] = {}
    
    def get_history(self, session_id: str, limit: int = 5) -> List[Dict[str, str]]:
        """Get recent conversation history."""
        if session_id not in self.conversations:
            return []
        return self.conversations[session_id][-limit:]
    
    def add_message(self, session_id: str, role: str, content: str):
        """Add a message to conversation history."""
        if session_id not in self.conversations:
            self.conversations[session_id] = []
        self.conversations[session_id].append({
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def set_api_context(self, session_id: str, api_name: str):
        """Store the API context for this conversation."""
        self.api_context[session_id] = api_name
    
    def get_api_context(self, session_id: str) -> Optional[str]:
        """Get the last mentioned API name."""
        return self.api_context.get(session_id)
    
    def clear_session(self, session_id: str):
        """Clear a session's history."""
        if session_id in self.conversations:
            del self.conversations[session_id]
        if session_id in self.api_context:
            del self.api_context[session_id]


# Global conversation manager
conversation_mgr = ConversationManager()


# ============================================
# Request/Response Models
# ============================================

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None  # For conversation continuity
    api_name: Optional[str] = None  # Optional API name to filter RAG results
    message_history: Optional[List[Dict[str, str]]] = None  # Explicit history from frontend


class ChatResponse(BaseModel):
    answer: Any
    intent: str
    requires_rag: bool
    is_structured: bool = False
    session_id: Optional[str] = None
    sources: Optional[List[str]] = None
    confidence: str = "High"


# Greeting patterns - simple messages that don't need RAG
GREETING_PATTERNS = [
    "hi", "hello", "hey", "hi there", "greetings", "howdy", "hola",
    "good morning", "good afternoon", "good evening", "good night",
    "what's up", "whats up", "wassup", "sup", "yo"
]

# Keywords to detect intent
TEST_CASE_KEYWORDS = [
    "test case", "test cases", "generate", "create", "write",
    "functional", "regression", "edge case", "boundary", "negative",
    "positive", "smoke", "sanity", "integration", "e2e", "api test"
]

PAYLOAD_KEYWORDS = [
    "payload", "request body", "json", "body", "modify", "update",
    "create payload", "sample request", "request payload"
]

# Correction/Feedback keywords
CORRECTION_KEYWORDS = [
    "wrong", "incorrect", "incomplete", "not correct", "error", 
    "this is", "that's wrong", "give more", "add more", "more test",
    "additional", "extra", "missing", "not enough", "only 3"
]

# API name patterns for better detection
API_PATTERNS = {
    "login": ["login", "auth", "sign in", "authentication"],
    "user": ["user", "users", "profile", "account"],
    "pet": ["pet", "pets", "animal"],
    "store": ["store", "order", "place order", "purchase"],
    "inventory": ["inventory", "stock", "product"],
    "payment": ["payment", "transaction", "billing"]
}


def detect_greeting(message: str) -> bool:
    """Check if message is a simple greeting."""
    msg_lower = message.lower().strip()
    # Remove punctuation for better matching
    msg_clean = re.sub(r'[^\w\s]', '', msg_lower)
    
    # Check exact matches and patterns
    for pattern in GREETING_PATTERNS:
        if msg_clean == pattern or msg_clean.startswith(pattern + " "):
            return True
    return False


def classify_intent(message: str) -> str:
    """Classify the intent of the user message."""
    msg_lower = message.lower()
    
    # Check for correction/feedback first
    correction_score = sum(1 for kw in CORRECTION_KEYWORDS if kw in msg_lower)
    if correction_score > 0:
        return "correction"
    
    # Check for test case request
    test_case_score = sum(1 for kw in TEST_CASE_KEYWORDS if kw in msg_lower)
    
    # Check for payload request
    payload_score = sum(1 for kw in PAYLOAD_KEYWORDS if kw in msg_lower)
    
    # Determine intent based on scores
    if test_case_score >= 2 or payload_score >= 2:
        if test_case_score >= payload_score:
            return "test_case_generation"
        else:
            return "payload_modification"
    elif test_case_score == 1 or payload_score == 1:
        return "general_query"
    else:
        return "general_query"


def get_greeting_response(message: str) -> dict:
    """Generate a simple greeting response without RAG."""
    msg_lower = message.lower().strip()
    
    responses = {
        "hi": "Hello! I'm your AI QA Copilot. I can help you generate API test cases, create payloads, and more. What would you like to work on?",
        "hello": "Hi there! How can I assist you today?",
        "hey": "Hey! What can I help you with?",
        "greetings": "Greetings! I'm here to help with your API testing needs. Just let me know what you'd like to do.",
    }
    
    msg_clean = re.sub(r'[^\w\s]', '', msg_lower)
    for key, response in responses.items():
        if msg_clean == key or msg_clean.startswith(key + " "):
            return {
                "answer": response,
                "intent": "greeting",
                "requires_rag": False
            }
    
    # Default greeting response
    return {
        "answer": "Hello! I'm your AI QA Copilot. I can help you generate API test cases, create payloads, and analyze API documentation. What would you like to work on?",
        "intent": "greeting",
        "requires_rag": False
    }


@router.post("/chat")
def chat(req: ChatRequest):
    message = req.message.strip()
    
    # Generate session_id if not provided
    session_id = req.session_id or f"session_{hash(message) % 100000}"
    
    # Get conversation history (from explicit history or stored)
    history = req.message_history or []
    if not history and req.session_id:
        history = conversation_mgr.get_history(req.session_id, limit=5)
    
    # Step 1: Check for greeting
    if detect_greeting(message):
        response = get_greeting_response(message)
        response["session_id"] = session_id
        return response
    
    # Step 2: Classify intent
    intent = classify_intent(message)
    
    # Step 3: Extract API name from message or use provided one
    api_name = req.api_name
    if not api_name:
        # Try to detect API name from message
        api_name = _extract_api_name(message)
    
    # Store API context if found
    if api_name:
        conversation_mgr.set_api_context(session_id, api_name)
    
    # Step 4: Build conversation context for prompt
    conversation_context = _build_conversation_context(history)
    
    # Step 5: Handle correction/feedback intent
    if intent == "correction":
        return _handle_correction(message, history, session_id, api_name)
    
    # Step 6: For general queries without specific keywords
    if intent == "general_query":
        query_vector = embedder.embed_text(message)
        results = store.similarity_search_by_vector(
            query_embedding=query_vector,
            k=3
        )
        
        if not results:
            return {
                "answer": "I couldn't find relevant API documentation for your query. Could you please provide more details about the API you're working with?",
                "intent": "general_query",
                "requires_rag": True,
                "session_id": session_id,
                "confidence": "Low"
            }
        
        context = "\n\n".join([r["content"] for r in results])
        sources = [r.get("source", "Unknown") for r in results]
        
        prompt = f"""
{conversation_context}

Context from API documentation:
{context}

User Question:
{message}

Provide a clear, concise answer based on the documentation above.
If the question is not related to API testing, politely redirect to API-related topics.
"""
        answer = llm.generate(prompt)
        
        # Store conversation
        conversation_mgr.add_message(session_id, "user", message)
        conversation_mgr.add_message(session_id, "assistant", answer)
        
        return {
            "answer": answer,
            "intent": "general_query",
            "requires_rag": True,
            "session_id": session_id,
            "sources": sources,
            "confidence": "High"
        }
    
    # Step 6: For test case and payload requests, use full RAG pipeline
    query_vector = embedder.embed_text(message)
    
    # Use API name to filter results if provided
    results = store.similarity_search_by_vector(
        query_embedding=query_vector,
        k=5
    )
    
    # Filter results by API name if specified
    if api_name:
        results = _filter_by_api(results, api_name)
    
    # If no results after filtering, try without filter
    if not results:
        results = store.similarity_search_by_vector(
            query_embedding=query_vector,
            k=5
        )
    
    context = "\n\n".join([r["content"] for r in results])
    sources = [r.get("source", "Unknown") for r in results]
    
    # Check confidence based on results
    confidence = "High" if len(results) >= 3 else ("Medium" if results else "Low")
    
    # Build intent-specific prompt with conversation context
    if intent == "test_case_generation":
        prompt = f"""
{conversation_context}

You are a Senior QA Automation Engineer.

API Documentation from Swagger:
{context}

User Request:
{message}

Generate API test cases for the requested API endpoint.

IMPORTANT: 
- Generate AT LEAST 8-10 test cases (not just 3)
- Include various categories: positive, negative, boundary, edge cases
- Only generate test cases for the API explicitly mentioned in the request
- If the context doesn't contain relevant documentation for the requested API, say so clearly

IMPORTANT: Return your response as a valid JSON object with this exact structure:
{{
    "intro": "Brief introduction (1-2 sentences)",
    "endpoint": "The API endpoint path",
    "method": "HTTP method (GET, POST, PUT, DELETE, etc.)",
    "test_cases": [
        {{
            "id": "TC-001",
            "name": "Test case name",
            "description": "What this test verifies",
            "priority": "High/Medium/Low",
            "expected_result": "Expected HTTP status code and response"
        }}
    ],
    "payload": "Complete sample JSON payload matching the API schema"
}}

Only include the JSON output, no additional text or markdown formatting.
"""
    else:  # payload_modification
        prompt = f"""
{conversation_context}

You are a Senior QA Automation Engineer.

API Documentation from Swagger:
{context}

User Request:
{message}

Generate or modify the API payload as requested.

IMPORTANT: 
- Only generate payload for the API explicitly mentioned in the request
- If no specific API is mentioned, use the context provided above
- If the context doesn't contain relevant documentation for the requested API, say so clearly

IMPORTANT: Return your response as a valid JSON object with this exact structure:
{{
    "intro": "Brief description of the payload",
    "endpoint": "The API endpoint path",
    "method": "HTTP method",
    "payload": "The JSON payload",
    "description": "Description of each field in the payload"
}}

Only include the JSON output, no additional text or markdown formatting.
"""

    raw_answer = llm.generate(prompt)
    
    # Try to parse JSON from the response
    try:
        json_match = re.search(r'\{[\s\S]*\}', raw_answer)
        if json_match:
            parsed = json.loads(json_match.group())
            
            # Store conversation
            conversation_mgr.add_message(session_id, "user", message)
            conversation_mgr.add_message(session_id, "assistant", raw_answer)
            
            return {
                "answer": parsed,
                "intent": intent,
                "requires_rag": True,
                "is_structured": True,
                "session_id": session_id,
                "sources": sources,
                "confidence": confidence
            }
    except (json.JSONDecodeError, AttributeError):
        pass
    
    # If JSON parsing fails, return as-is but wrap in structure
    conversation_mgr.add_message(session_id, "user", message)
    conversation_mgr.add_message(session_id, "assistant", raw_answer)
    
    return {
        "answer": raw_answer,
        "intent": intent,
        "requires_rag": True,
        "is_structured": False,
        "session_id": session_id,
        "sources": sources,
        "confidence": confidence
    }


def _extract_api_name(message: str) -> Optional[str]:
    """Extract API name from user message using patterns."""
    msg_lower = message.lower()
    
    # Check each API category and its patterns
    for api_name, patterns in API_PATTERNS.items():
        for pattern in patterns:
            if pattern in msg_lower:
                return api_name
    
    # Also check for direct endpoint patterns
    direct_patterns = [
        "/store/order", "/orders", "place order", "order placement",
        "/pet", "/pets", "pet store",
        "/user", "/users", "user management",
        "/login", "/auth", "authentication"
    ]
    
    for pattern in direct_patterns:
        if pattern in msg_lower:
            if "order" in pattern or "store" in pattern:
                return "store"
            elif "pet" in pattern:
                return "pet"
            elif "user" in pattern:
                return "user"
            elif "login" in pattern or "auth" in pattern:
                return "login"
    
    return None


def _filter_by_api(results: List[Dict], api_name: str) -> List[Dict]:
    """Filter RAG results by API name."""
    api_lower = api_name.lower()
    filtered = []
    
    for r in results:
        content = r.get("content", "").lower()
        source = r.get("source", "").lower()
        
        # Check if content or source contains the API name
        if api_lower in content or api_lower in source:
            filtered.append(r)
    
    return filtered


def _build_conversation_context(history: List[Dict[str, str]]) -> str:
    """Build conversation context from message history."""
    if not history:
        return ""
    
    context_lines = ["Conversation History:"]
    for msg in history:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        # Truncate long messages
        if len(content) > 200:
            content = content[:200] + "..."
        context_lines.append(f"- {role}: {content}")
    
    return "\n".join(context_lines)


def _handle_correction(message: str, history: List[Dict], session_id: str, api_name: Optional[str]) -> dict:
    """Handle user corrections/feedback and generate improved response."""
    
    # Get the previous response from history
    prev_response = None
    prev_request = None
    for i, msg in enumerate(history):
        if msg.get("role") == "assistant":
            prev_response = msg.get("content", "")
        elif msg.get("role") == "user" and prev_response is None:
            prev_request = msg.get("content", "")
    
    # Determine the type of correction
    msg_lower = message.lower()
    
    # Get API context from conversation or use provided
    effective_api = api_name or conversation_mgr.get_api_context(session_id) or "store"
    
    # Build correction prompt
    correction_prompt = f"""
You are a Senior QA Automation Engineer. The user is providing feedback on a previous response.

Previous User Request:
{prev_request if prev_request else "Generate test cases for Store Order API"}

Previous Response:
{prev_response if prev_response else "No previous response"}

User Feedback/Correction:
{message}

Based on the feedback, generate an improved response for the {effective_api} API.

IMPORTANT:
- Acknowledge the user's feedback
- Generate MORE test cases (at least 8-10) if they said "not enough" or "only 3"
- Generate CORRECT test cases if they said "wrong" or "incorrect"
- Generate COMPLETE payload if they said "incomplete"
- Use the correct API schema from the documentation

Return as JSON:
{{
    "intro": "Acknowledge the feedback and explain what you're providing",
    "endpoint": "The API endpoint path",
    "method": "HTTP method",
    "test_cases": [
        {{
            "id": "TC-001",
            "name": "Test case name",
            "description": "What this test verifies",
            "priority": "High/Medium/Low",
            "expected_result": "Expected HTTP status code and response"
        }}
    ],
    "payload": "Complete sample JSON payload matching the API schema"
}}

Only include the JSON output, no additional text.
"""
    
    # Try to get relevant documentation
    query_vector = embedder.embed_text(f"{effective_api} API store order place")
    results = store.similarity_search_by_vector(query_embedding=query_vector, k=5)
    context = "\n\n".join([r["content"] for r in results])
    sources = [r.get("source", "Unknown") for r in results]
    
    # Add context to prompt
    full_prompt = f"""
API Documentation:
{context}

{correction_prompt}
"""
    
    raw_answer = llm.generate(full_prompt)
    
    # Try to parse JSON
    try:
        json_match = re.search(r'\{[\s\S]*\}', raw_answer)
        if json_match:
            parsed = json.loads(json_match.group())
            
            # Store conversation
            conversation_mgr.add_message(session_id, "user", message)
            conversation_mgr.add_message(session_id, "assistant", raw_answer)
            
            return {
                "answer": parsed,
                "intent": "correction",
                "requires_rag": True,
                "is_structured": True,
                "session_id": session_id,
                "sources": sources,
                "feedback_acknowledged": True,
                "confidence": "High"
            }
    except (json.JSONDecodeError, AttributeError):
        pass
    
    # If JSON parsing fails, return a helpful text response
    conversation_mgr.add_message(session_id, "user", message)
    conversation_mgr.add_message(session_id, "assistant", raw_answer)
    
    return {
        "answer": f"I understand your feedback. Let me regenerate the test cases for the Store Order API.\n\n{raw_answer}",
        "intent": "correction",
        "requires_rag": True,
        "is_structured": False,
        "session_id": session_id,
        "sources": sources,
        "feedback_acknowledged": True,
        "confidence": "Medium"
    }
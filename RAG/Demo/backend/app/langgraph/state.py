"""LangGraph State Schema - Defines the workflow state"""

from typing import TypedDict, List, Optional, Dict, Any
from pydantic import BaseModel, Field


class RetrievedContext(TypedDict):
    content: str
    metadata: dict
    score: float


class TestCase(BaseModel):
    name: str
    description: str
    endpoint: str
    method: str
    parameters: dict
    expected_status: int
    request_body: Optional[dict] = None


class GraphState(TypedDict):
    user_query: str
    retrieved_context: List[RetrievedContext]
    retrieval_attempts: int
    grade_result: str
    grade_reason: str
    rewritten_query: Optional[str]
    generated_test_cases: List[TestCase]
    validation_result: str
    validation_reason: str
    validation_attempts: int
    final_answer: Optional[str]
    error_message: Optional[str]
    conversation_history: List[Dict[str, Any]]
    previous_context: Dict[str, Any]
    generated_response: str
    multi_agent_analysis: Dict[str, Any]
    enhanced_response: Optional[str]
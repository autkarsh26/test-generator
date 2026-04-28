"""LangGraph State Schema - Defines the workflow state"""

from typing import TypedDict, List, Optional, Dict, Any
from pydantic import BaseModel, Field


class RetrievedContext(TypedDict):
    """Single retrieved document context"""
    content: str
    metadata: dict
    score: float


class TestCase(BaseModel):
    """Generated test case"""
    name: str
    description: str
    endpoint: str
    method: str
    parameters: dict
    expected_status: int
    request_body: Optional[dict] = None


class GraphState(TypedDict):
    """Main state for the LangGraph workflow"""
    
    # User input
    user_query: str
    
    # Retrieval stage
    retrieved_context: List[RetrievedContext]
    retrieval_attempts: int
    
    # Grading stage
    grade_result: str  # "useful" | "partial" | "poor"
    grade_reason: str
    
    # Rewrite stage
    rewritten_query: Optional[str]
    
    # Generation stage
    generated_test_cases: List[TestCase]
    
    # Validation stage
    validation_result: str  # "valid" | "hallucinated" | "needs_revision"
    validation_reason: str
    validation_attempts: int
    
    # Final output
    final_answer: Optional[str]
    error_message: Optional[str]
    
    # Interactive conversation support
    conversation_history: List[Dict[str, Any]]  # Previous messages
    previous_context: Dict[str, Any]  # Context from previous turns
    generated_response: str  # Current generated response
    multi_agent_analysis: Dict[str, Any]  # Multi-agent analysis results
    enhanced_response: Optional[str]  # Enhanced response after analysis
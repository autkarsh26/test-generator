"""LangGraph Workflow - Main orchestration of the self-correction pipeline"""

from typing import Dict, Any
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from app.langgraph.state import GraphState
from app.langgraph.nodes.retrieve import retrieve_node
from app.langgraph.nodes.grade_context import grade_context_node
from app.langgraph.nodes.rewrite import rewrite_node
from app.langgraph.nodes.generate import generate_node
from app.langgraph.nodes.validate_answer import validate_answer_node


def should_rewrite(state: GraphState) -> str:
    """Determine if we need to rewrite the query"""
    grade = state.get("grade_result", "")
    if grade == "poor":
        return "rewrite"
    return "generate"


def should_regenerate(state: GraphState) -> str:
    """Determine if we need to regenerate test cases"""
    validation = state.get("validation_result", "")
    if validation == "hallucinated":
        return "generate"
    return "finish"


def create_langgraph_workflow():
    """Create and compile the LangGraph workflow"""
    
    # Create the workflow graph
    workflow = StateGraph(GraphState)
    
    # Add nodes
    workflow.add_node("retrieve", lambda state: retrieve_node.invoke(state))
    workflow.add_node("grade_context", lambda state: grade_context_node.invoke(state))
    workflow.add_node("rewrite", lambda state: rewrite_node.invoke(state))
    workflow.add_node("generate", lambda state: generate_node.invoke(state))
    workflow.add_node("validate_answer", lambda state: validate_answer_node.invoke(state))
    
    # Set entry point
    workflow.set_entry_point("retrieve")
    
    # Add edges
    workflow.add_edge("retrieve", "grade_context")
    
    # Conditional edge from grade to rewrite or generate
    workflow.add_conditional_edges(
        "grade_context",
        should_rewrite,
        {
            "rewrite": "rewrite",
            "generate": "generate"
        }
    )
    
    # From rewrite, loop back to retrieve
    workflow.add_edge("rewrite", "retrieve")
    
    # From generate, go to validate
    workflow.add_edge("generate", "validate_answer")
    
    # Conditional edge from validate to regenerate or finish
    workflow.add_conditional_edges(
        "validate_answer",
        should_regenerate,
        {
            "generate": "generate",
            "finish": END
        }
    )
    
    # Compile with checkpointer for state management
    checkpointer = MemorySaver()
    compiled_workflow = workflow.compile(checkpointer=checkpointer)
    
    return compiled_workflow


# Singleton instance
langgraph_workflow = create_langgraph_workflow()


def run_workflow(user_query: str) -> Dict[str, Any]:
    """
    Run the LangGraph workflow with a user query.
    
    Args:
        user_query: The user's question about API documentation
        
    Returns:
        Dictionary containing the workflow results
    """
    
    # Initial state
    initial_state = GraphState(
        user_query=user_query,
        retrieved_context=[],
        retrieval_attempts=0,
        grade_result="",
        grade_reason="",
        rewritten_query=None,
        generated_test_cases=[],
        validation_result="",
        validation_reason="",
        validation_attempts=0,
        final_answer=None,
        error_message=None
    )
    
    # Run the workflow
    result = langgraph_workflow.invoke(initial_state)
    
    return result
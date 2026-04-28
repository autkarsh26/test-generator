"""Enhanced Interactive Workflow - ChatGPT-like multi-turn conversations"""

import os
from typing import Dict, Any, List, Optional
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from app.langgraph.state import GraphState
from app.langgraph.session_manager import session_manager
from app.langgraph.multi_agent_coordinator import multi_agent_coordinator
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


def create_interactive_workflow():
    """Create and compile the interactive LangGraph workflow"""
    
    # Create the workflow graph
    workflow = StateGraph(GraphState)
    
    # Add nodes
    workflow.add_node("retrieve", lambda state: retrieve_node.invoke(state))
    workflow.add_node("grade_context", lambda state: grade_context_node.invoke(state))
    workflow.add_node("rewrite", lambda state: rewrite_node.invoke(state))
    workflow.add_node("generate", lambda state: generate_node.invoke(state))
    workflow.add_node("validate_answer", lambda state: validate_answer_node.invoke(state))
    workflow.add_node("multi_agent_analysis", lambda state: _run_multi_agent_analysis(state))
    workflow.add_node("enhance_response", lambda state: _run_response_enhancement(state))
    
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
    
    # After validation, run multi-agent analysis
    workflow.add_edge("validate_answer", "multi_agent_analysis")
    
    # Conditional edge from analysis to enhance or finish
    workflow.add_conditional_edges(
        "multi_agent_analysis",
        _should_enhance,
        {
            "enhance": "enhance_response",
            "finish": END
        }
    )
    
    # From enhancement, finish
    workflow.add_edge("enhance_response", END)
    
    # Compile with checkpointer for state management
    checkpointer = MemorySaver()
    compiled_workflow = workflow.compile(checkpointer=checkpointer)
    
    return compiled_workflow


def _run_multi_agent_analysis(state: Dict[str, Any]) -> Dict[str, Any]:
    """Run multi-agent analysis on the current state"""
    
    # Prepare state for agents
    agent_state = {
        "user_query": state.get("user_query", ""),
        "retrieved_context": state.get("retrieved_context", []),
        "conversation_history": state.get("conversation_history", []),
        "generated_response": state.get("generated_response", ""),
        "previous_context": state.get("previous_context", {})
    }
    
    # Run all agents
    results = multi_agent_coordinator.analyze_with_agents(agent_state)
    
    return {
        "multi_agent_analysis": results
    }


def _should_enhance(state: GraphState) -> str:
    """Determine if response should be enhanced"""
    analysis = state.get("multi_agent_analysis", {})
    final = analysis.get("final_analysis", {})
    
    # Enhance if score is below threshold or there are warnings
    score = final.get("overall_score", 0)
    if score < 70 or final.get("warnings"):
        return "enhance"
    return "finish"


def _run_response_enhancement(state: Dict[str, Any]) -> Dict[str, Any]:
    """Enhance the response based on multi-agent analysis"""
    
    analysis = state.get("multi_agent_analysis", {})
    enhancement = analysis.get("agent_results", {}).get("response_enhancer", {}).get("enhancement", {})
    
    if enhancement:
        return {
            "enhanced_response": enhancement.get("enhanced_response"),
            "additions": enhancement.get("additions", {})
        }
    
    return {}


def create_session_workflow(session_id: str, user_query: str) -> Dict[str, Any]:
    """
    Create and run an interactive workflow for a session.
    Similar to ChatGPT's conversation flow.
    
    Args:
        session_id: The session ID for conversation history
        user_query: The user's current message
        
    Returns:
        Dictionary containing the workflow results with session context
    """
    
    # Get session context
    session = session_manager.get_session(session_id)
    if not session:
        # Create new session if doesn't exist
        session_id = session_manager.create_session()
        session = session_manager.get_session(session_id)
    
    # Get conversation history
    conversation_history = session_manager.get_conversation_history(session_id, last_n=10)
    
    # Get previous context
    previous_context = {}
    ctx = session_manager.get_context(session_id)
    if ctx:
        previous_context = {
            "retrieved_docs": ctx.retrieved_docs,
            "analyzed_topics": ctx.analyzed_topics,
            "test_cases": ctx.generated_test_cases,
            "preferences": ctx.user_preferences
        }
    
    # Initial state with session context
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
        error_message=None,
        conversation_history=conversation_history,
        previous_context=previous_context
    )
    
    # Run the workflow
    interactive_workflow = create_interactive_workflow()
    result = interactive_workflow.invoke(initial_state)
    
    # Update session with results
    _update_session_with_results(session_id, user_query, result)
    
    return result


def _update_session_with_results(session_id: str, user_query: str, result: Dict[str, Any]):
    """Update session with the workflow results"""
    
    # Add user message
    session_manager.add_message(session_id, "user", user_query)
    
    # Build assistant response
    response_text = _build_response_text(result)
    session_manager.add_message(session_id, "assistant", response_text)
    
    # Update context
    retrieved_docs = result.get("retrieved_context", [])
    test_cases = result.get("generated_test_cases", [])
    
    # Get analyzed topics from multi-agent analysis
    analysis = result.get("multi_agent_analysis", {})
    final_analysis = analysis.get("final_analysis", {})
    analyzed_topics = final_analysis.get("suggested_follow_ups", [])
    
    session_manager.update_context(
        session_id,
        retrieved_docs=retrieved_docs,
        analyzed_topics=analyzed_topics,
        generated_test_cases=test_cases
    )
    
    # Update title if first message
    session = session_manager.get_session(session_id)
    if session and len(session.messages) <= 2:
        # Use first part of user query as title
        title = user_query[:50] + "..." if len(user_query) > 50 else user_query
        session_manager.update_title(session_id, title)


def _build_response_text(result: Dict[str, Any]) -> str:
    """Build a comprehensive response text"""
    
    test_cases = result.get("generated_test_cases", [])
    analysis = result.get("multi_agent_analysis", {})
    final_analysis = analysis.get("final_analysis", {})
    
    # Build response
    lines = []
    
    # Status
    lines.append("🤖 AI Response")
    lines.append("=" * 40)
    
    # Test cases
    if test_cases:
        lines.append(f"\n📋 Generated {len(test_cases)} Test Cases:\n")
        for i, tc in enumerate(test_cases[:5], 1):
            lines.append(f"  {i}. **{tc.get('name', 'Test')}**")
            lines.append(f"     Endpoint: `{tc.get('method', 'GET')} {tc.get('endpoint', '')}`")
            if tc.get('description'):
                lines.append(f"     {tc.get('description')[:100]}")
            lines.append("")
    
    # Analysis summary
    if final_analysis:
        lines.append(f"\n📊 Analysis Summary:")
        lines.append(f"  • Overall Score: {final_analysis.get('overall_score', 0):.0f}/100")
        lines.append(f"  • Completeness: {final_analysis.get('completeness', 'unknown')}")
        lines.append(f"  • Correctness: {final_analysis.get('correctness', 'unknown')}")
        
        if final_analysis.get("suggested_follow_ups"):
            lines.append(f"\n💡 Suggested Follow-ups:")
            for follow_up in final_analysis["suggested_follow_ups"][:3]:
                lines.append(f"  • {follow_up}")
    
    # Enhancement
    enhancement = result.get("enhanced_response")
    if enhancement:
        lines.append(f"\n✨ Enhanced Response:")
        lines.append(enhancement[:500])
    
    return "\n".join(lines)


# Singleton instance
interactive_workflow = create_interactive_workflow()


def run_interactive_chat(session_id: str, user_message: str) -> Dict[str, Any]:
    """
    Run an interactive chat session.
    
    Args:
        session_id: The session ID (creates new if None)
        user_message: The user's message
        
    Returns:
        Dictionary with response and session info
    """
    
    # Create session if needed
    if not session_id:
        session_id = session_manager.create_session()
    
    # Run workflow
    result = create_session_workflow(session_id, user_message)
    
    # Get session stats
    stats = session_manager.get_session_stats(session_id)
    
    return {
        "session_id": session_id,
        "response": _build_response_text(result),
        "test_cases": result.get("generated_test_cases", []),
        "analysis": result.get("multi_agent_analysis", {}).get("final_analysis", {}),
        "sources": len(result.get("retrieved_context", [])),
        "session_stats": stats
    }


def get_conversation(session_id: str) -> Dict[str, Any]:
    """Get full conversation history for a session"""
    
    history = session_manager.get_conversation_history(session_id)
    stats = session_manager.get_session_stats(session_id)
    context = session_manager.get_context(session_id)
    
    return {
        "session_id": session_id,
        "history": history,
        "stats": stats,
        "context": {
            "retrieved_docs_count": len(context.retrieved_docs) if context else 0,
            "test_cases_count": len(context.generated_test_cases) if context else 0,
            "analyzed_topics": context.analyzed_topics if context else []
        }
    }


def list_conversations() -> List[Dict[str, Any]]:
    """List all conversations"""
    return session_manager.list_sessions()


def delete_conversation(session_id: str) -> bool:
    """Delete a conversation"""
    return session_manager.delete_session(session_id)
"""Multi-Agent Coordinator - Manages specialized agents for context analysis"""

import os
from typing import Dict, List, Any, Optional
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
import json


class BaseAgent:
    """Base class for all specialized agents"""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.llm = self._init_llm()
    
    def _init_llm(self):
        groq_api_key = os.getenv("GROQ_API_KEY", "")
        return ChatGroq(model="mixtral-8x7b-32768", groq_api_key=groq_api_key, temperature=0.1)
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError


class ContextAnalyzerAgent(BaseAgent):
    """Analyzes retrieved context for completeness and relevance"""
    
    def __init__(self):
        super().__init__("ContextAnalyzer", "Analyzes retrieved context for completeness")
        
        self.prompt = ChatPromptTemplate.from_template(
            """You are a Context Analysis Expert. Analyze the retrieved API documentation.

            USER QUERY: {user_query}
            RETRIEVED CONTEXT: {context}
            CONVERSATION HISTORY: {history}

            Respond with ONLY a JSON object:
            {{
                "completeness_score": 85,
                "missing_info": ["list"],
                "relevant_endpoints": ["list"],
                "key_parameters": {{}},
                "suggested_follow_ups": ["list"]
            }}
            """
        )
        self.chain = self.prompt | self.llm | JsonOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        user_query = state.get("user_query", "")
        retrieved_context = state.get("retrieved_context", [])
        conversation_history = state.get("conversation_history", [])
        
        if not retrieved_context:
            return {"analysis": {"completeness_score": 0, "missing_info": ["No context"], "relevant_endpoints": [], "key_parameters": {}, "suggested_follow_ups": []}}
        
        context_text = "\n\n".join([f"--- {doc.get('metadata', {}).get('title', 'API')} ---\n{doc.get('content', '')[:1000]}" for doc in retrieved_context])
        history_text = "\n".join([f"{msg.get('role', 'unknown')}: {msg.get('content', '')[:200]}" for msg in conversation_history[-5:]])
        
        try:
            result = self.chain.invoke({"user_query": user_query, "context": context_text, "history": history_text})
            return {"analysis": result}
        except Exception as e:
            return {"analysis": {"completeness_score": 50, "missing_info": [f"Error: {str(e)}"], "relevant_endpoints": [], "key_parameters": {}, "suggested_follow_ups": []}}


class CorrectnessValidatorAgent(BaseAgent):
    """Validates correctness of generated responses"""
    
    def __init__(self):
        super().__init__("CorrectnessValidator", "Validates response correctness")
        
        self.prompt = ChatPromptTemplate.from_template(
            """You are a Technical Correctness Validator.

            USER QUERY: {user_query}
            SOURCE DOCUMENTATION: {context}
            GENERATED RESPONSE: {generated_response}

            Respond with ONLY a JSON object:
            {{"is_correct": true, "errors": [], "warnings": [], "corrected_info": []}}
            """
        )
        self.chain = self.prompt | self.llm | JsonOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        user_query = state.get("user_query", "")
        retrieved_context = state.get("retrieved_context", [])
        generated_response = state.get("generated_response", "")
        
        if not generated_response:
            return {"validation": {"is_correct": True, "errors": [], "warnings": []}}
        
        context_text = "\n\n".join([f"--- {doc.get('metadata', {}).get('title', 'API')} ---\n{doc.get('content', '')[:800]}" for doc in retrieved_context[:5]])
        
        try:
            result = self.chain.invoke({"user_query": user_query, "context": context_text, "generated_response": generated_response})
            return {"validation": result}
        except Exception as e:
            return {"validation": {"is_correct": False, "errors": [f"Error: {str(e)}"], "warnings": [], "corrected_info": []}}


class CompletenessCheckerAgent(BaseAgent):
    """Checks if response is complete"""
    
    def __init__(self):
        super().__init__("CompletenessChecker", "Checks response completeness")
        
        self.prompt = ChatPromptTemplate.from_template(
            """You are a Completeness Expert.

            USER QUERY: {user_query}
            GENERATED RESPONSE: {generated_response}
            PREVIOUS CONTEXT: {previous_context}

            Respond with ONLY a JSON object:
            {{"completeness": "full|partial|incomplete", "missing_aspects": [], "coverage_details": {{}}, "follow_up_needed": "yes|no", "follow_up_suggestions": []}}
            """
        )
        self.chain = self.prompt | self.llm | JsonOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        user_query = state.get("user_query", "")
        generated_response = state.get("generated_response", "")
        previous_context = state.get("previous_context", {})
        
        if not generated_response:
            return {"completeness_check": {"completeness": "incomplete", "missing_aspects": ["No response"], "coverage_details": {}, "follow_up_needed": "yes", "follow_up_suggestions": []}}
        
        prev_text = ""
        if previous_context.get("test_cases"):
            prev_text += f"Previous test cases: {len(previous_context['test_cases'])}\n"
        
        try:
            result = self.chain.invoke({"user_query": user_query, "generated_response": generated_response[:2000], "previous_context": prev_text})
            return {"completeness_check": result}
        except Exception as e:
            return {"completeness_check": {"completeness": "partial", "missing_aspects": [f"Error: {str(e)}"], "coverage_details": {}, "follow_up_needed": "yes", "follow_up_suggestions": []}}


class ResponseEnhancerAgent(BaseAgent):
    """Enhances generated responses"""
    
    def __init__(self):
        super().__init__("ResponseEnhancer", "Enhances responses with more details")
        
        self.prompt = ChatPromptTemplate.from_template(
            """You are a Response Enhancement Expert.

            USER QUERY: {user_query}
            CURRENT RESPONSE: {current_response}
            RETRIEVED CONTEXT: {context}

            Respond with ONLY a JSON object:
            {{"enhanced_response": "text", "additions": {{"examples": [], "related_endpoints": [], "best_practices": [], "pitfalls": [], "tips": []}}}}
            """
        )
        self.chain = self.prompt | self.llm | JsonOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        user_query = state.get("user_query", "")
        current_response = state.get("generated_response", "")
        retrieved_context = state.get("retrieved_context", [])
        
        if not current_response:
            return {"enhancement": None}
        
        context_text = "\n\n".join([f"--- {doc.get('metadata', {}).get('title', 'API')} ---\n{doc.get('content', '')[:500]}" for doc in retrieved_context[:3]])
        
        try:
            result = self.chain.invoke({"user_query": user_query, "current_response": current_response[:1500], "context": context_text})
            return {"enhancement": result}
        except Exception as e:
            return {"enhancement": None}


class MultiAgentCoordinator:
    """Coordinates multiple specialized agents"""
    
    def __init__(self):
        self.context_analyzer = ContextAnalyzerAgent()
        self.correctness_validator = CorrectnessValidatorAgent()
        self.completeness_checker = CompletenessCheckerAgent()
        self.response_enhancer = ResponseEnhancerAgent()
    
    def analyze_with_agents(self, state: Dict[str, Any]) -> Dict[str, Any]:
        results = {"agent_results": {}, "final_analysis": {}}
        
        results["agent_results"]["context_analyzer"] = self.context_analyzer.invoke(state)
        results["agent_results"]["correctness_validator"] = self.correctness_validator.invoke(state)
        results["agent_results"]["completeness_checker"] = self.completeness_checker.invoke(state)
        results["agent_results"]["response_enhancer"] = self.response_enhancer.invoke(state)
        
        results["final_analysis"] = self._compile_final_analysis(results["agent_results"])
        return results
    
    def _compile_final_analysis(self, agent_results: Dict[str, Any]) -> Dict[str, Any]:
        context_analysis = agent_results.get("context_analyzer", {}).get("analysis", {})
        validation = agent_results.get("correctness_validator", {}).get("validation", {})
        completeness = agent_results.get("completeness_checker", {}).get("completeness_check", {})
        enhancement = agent_results.get("response_enhancer", {}).get("enhancement", {})
        
        scores = []
        if context_analysis.get("completeness_score"):
            scores.append(context_analysis["completeness_score"])
        if validation.get("is_correct") is not None:
            scores.append(100 if validation["is_correct"] else 50)
        if completeness.get("completeness") == "full":
            scores.append(100)
        elif completeness.get("completeness") == "partial":
            scores.append(70)
        else:
            scores.append(40)
        
        overall_score = sum(scores) / len(scores) if scores else 0
        
        return {"overall_score": overall_score, "context_quality": context_analysis.get("completeness_score", 0),
                "correctness": "valid" if validation.get("is_correct") else "needs_correction",
                "completeness": completeness.get("completeness", "unknown"), "has_enhancements": enhancement is not None,
                "missing_info": context_analysis.get("missing_info", []), "errors": validation.get("errors", []),
                "warnings": validation.get("warnings", []), "suggested_follow_ups": context_analysis.get("suggested_follow_ups", []),
                "follow_up_needed": completeness.get("follow_up_needed", "no")}


multi_agent_coordinator = MultiAgentCoordinator()
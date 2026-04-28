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
        """Initialize LLM for the agent"""
        groq_api_key = os.getenv("GROQ_API_KEY", "")
        return ChatGroq(
            model="mixtral-8x7b-32768",
            groq_api_key=groq_api_key,
            temperature=0.1
        )
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Agent invocation - to be implemented by subclasses"""
        raise NotImplementedError


class ContextAnalyzerAgent(BaseAgent):
    """Analyzes retrieved context for completeness and relevance"""
    
    def __init__(self):
        super().__init__("ContextAnalyzer", "Analyzes retrieved context for completeness")
        
        self.prompt = ChatPromptTemplate.from_template(
            """You are a Context Analysis Expert. Your task is to thoroughly analyze 
            the retrieved API documentation and determine if it fully answers the user's query.

            USER QUERY: {user_query}

            RETRIEVED CONTEXT:
            {context}

            CONVERSATION HISTORY:
            {history}

            Analyze the context and provide:
            1. **Completeness Score**: 0-100% how well the context covers the query
            2. **Missing Information**: What key information is missing
            3. **Relevant Endpoints**: List of API endpoints that match the query
            4. **Key Parameters**: Important parameters for each endpoint
            5. **Suggested Follow-ups**: What user might ask next

            Respond with ONLY a JSON object:
            {{
                "completeness_score": 85,
                "missing_info": ["list of missing information"],
                "relevant_endpoints": ["list of endpoints"],
                "key_parameters": {{"endpoint": "parameters"}},
                "suggested_follow_ups": ["list of follow-up questions"]
            }}
            """
        )
        
        self.chain = self.prompt | self.llm | JsonOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the retrieved context"""
        
        user_query = state.get("user_query", "")
        retrieved_context = state.get("retrieved_context", [])
        conversation_history = state.get("conversation_history", [])
        
        if not retrieved_context:
            return {
                "analysis": {
                    "completeness_score": 0,
                    "missing_info": ["No context retrieved"],
                    "relevant_endpoints": [],
                    "key_parameters": {},
                    "suggested_follow_ups": []
                }
            }
        
        # Format context
        context_text = "\n\n".join([
            f"--- {doc.get('metadata', {}).get('title', 'API')} ---\n{doc.get('content', '')[:1000]}"
            for doc in retrieved_context
        ])
        
        # Format history
        history_text = "\n".join([
            f"{msg.get('role', 'unknown')}: {msg.get('content', '')[:200]}"
            for msg in conversation_history[-5:]
        ])
        
        try:
            result = self.chain.invoke({
                "user_query": user_query,
                "context": context_text,
                "history": history_text
            })
            
            return {"analysis": result}
            
        except Exception as e:
            return {
                "analysis": {
                    "completeness_score": 50,
                    "missing_info": [f"Analysis error: {str(e)}"],
                    "relevant_endpoints": [],
                    "key_parameters": {},
                    "suggested_follow_ups": []
                }
            }


class CorrectnessValidatorAgent(BaseAgent):
    """Validates correctness of generated responses against source docs"""
    
    def __init__(self):
        super().__init__("CorrectnessValidator", "Validates response correctness")
        
        self.prompt = ChatPromptTemplate.from_template(
            """You are a Technical Correctness Validator. Your task is to verify that
            the generated information is technically correct and matches the API documentation.

            USER QUERY: {user_query}

            SOURCE DOCUMENTATION:
            {context}

            GENERATED RESPONSE:
            {generated_response}

            Validate the following:
            1. **Endpoint Accuracy**: Do the mentioned endpoints exist in the docs?
            2. **Method Correctness**: Are HTTP methods (GET, POST, etc.) correct?
            3. **Parameter Validity**: Are the parameters valid for each endpoint?
            4. **Response Codes**: Are expected status codes appropriate?
            5. **Data Types**: Are parameter types correct?

            Respond with ONLY a JSON object:
            {{
                "is_correct": true,
                "errors": ["list of errors found"],
                "warnings": ["list of warnings"],
                "corrected_info": ["list of corrections made"]
            }}
            """
        )
        
        self.chain = self.prompt | self.llm | JsonOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate generated response"""
        
        user_query = state.get("user_query", "")
        retrieved_context = state.get("retrieved_context", [])
        generated_response = state.get("generated_response", "")
        
        if not generated_response:
            return {"validation": {"is_correct": True, "errors": [], "warnings": []}}
        
        # Format context
        context_text = "\n\n".join([
            f"--- {doc.get('metadata', {}).get('title', 'API')} ---\n{doc.get('content', '')[:800]}"
            for doc in retrieved_context[:5]
        ])
        
        try:
            result = self.chain.invoke({
                "user_query": user_query,
                "context": context_text,
                "generated_response": generated_response
            })
            
            return {"validation": result}
            
        except Exception as e:
            return {
                "validation": {
                    "is_correct": False,
                    "errors": [f"Validation error: {str(e)}"],
                    "warnings": [],
                    "corrected_info": []
                }
            }


class CompletenessCheckerAgent(BaseAgent):
    """Checks if response is complete and covers all aspects of the query"""
    
    def __init__(self):
        super().__init__("CompletenessChecker", "Checks response completeness")
        
        self.prompt = ChatPromptTemplate.from_template(
            """You are a Completeness Expert. Your task is to determine if the response
            fully covers all aspects of the user's query.

            USER QUERY: {user_query}

            GENERATED RESPONSE:
            {generated_response}

            PREVIOUS CONTEXT:
            {previous_context}

            Check for:
            1. **All Requirements Met**: Does the response address all parts of the query?
            2. **Examples Provided**: Are there code examples where applicable?
            3. **Edge Cases Covered**: Are error cases and edge cases mentioned?
            4. **Prerequisites Listed**: Are there any prerequisites mentioned?
            5. **Follow-up Needed**: Is there anything incomplete that needs follow-up?

            Respond with ONLY a JSON object:
            {{
                "completeness": "full" | "partial" | "incomplete",
                "missing_aspects": ["list of missing aspects"],
                "coverage_details": {{"aspect": "coverage_status"}},
                "follow_up_needed": "yes" | "no",
                "follow_up_suggestions": ["list of suggestions"]
            }}
            """
        )
        
        self.chain = self.prompt | self.llm | JsonOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Check completeness of response"""
        
        user_query = state.get("user_query", "")
        generated_response = state.get("generated_response", "")
        previous_context = state.get("previous_context", {})
        
        if not generated_response:
            return {
                "completeness_check": {
                    "completeness": "incomplete",
                    "missing_aspects": ["No response generated"],
                    "coverage_details": {},
                    "follow_up_needed": "yes",
                    "follow_up_suggestions": []
                }
            }
        
        # Format previous context
        prev_text = ""
        if previous_context.get("test_cases"):
            prev_text += f"Previous test cases: {len(previous_context['test_cases'])}\n"
        if previous_context.get("analyzed_topics"):
            prev_text += f"Discussed topics: {', '.join(previous_context['analyzed_topics'])}\n"
        
        try:
            result = self.chain.invoke({
                "user_query": user_query,
                "generated_response": generated_response[:2000],
                "previous_context": prev_text
            })
            
            return {"completeness_check": result}
            
        except Exception as e:
            return {
                "completeness_check": {
                    "completeness": "partial",
                    "missing_aspects": [f"Check error: {str(e)}"],
                    "coverage_details": {},
                    "follow_up_needed": "yes",
                    "follow_up_suggestions": []
                }
            }


class ResponseEnhancerAgent(BaseAgent):
    """Enhances generated responses with additional context and details"""
    
    def __init__(self):
        super().__init__("ResponseEnhancer", "Enhances responses with more details")
        
        self.prompt = ChatPromptTemplate.from_template(
            """You are a Response Enhancement Expert. Your task is to enhance the
            generated response with additional useful information.

            USER QUERY: {user_query}

            CURRENT RESPONSE:
            {current_response}

            RETRIEVED CONTEXT:
            {context}

            Enhance the response by adding:
            1. **Additional Examples**: More practical examples
            2. **Related Information**: Links to related API endpoints
            3. **Best Practices**: Industry best practices for this use case
            4. **Common Pitfalls**: Things to avoid
            5. **Additional Notes**: Tips and tricks

            Respond with ONLY a JSON object:
            {{
                "enhanced_response": "full enhanced response text",
                "additions": {{
                    "examples": ["list of additional examples"],
                    "related_endpoints": ["list of related endpoints"],
                    "best_practices": ["list of best practices"],
                    "pitfalls": ["list of common pitfalls"],
                    "tips": ["list of tips"]
                }}
            }}
            """
        )
        
        self.chain = self.prompt | self.llm | JsonOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance the response"""
        
        user_query = state.get("user_query", "")
        current_response = state.get("generated_response", "")
        retrieved_context = state.get("retrieved_context", [])
        
        if not current_response:
            return {"enhancement": None}
        
        # Format context
        context_text = "\n\n".join([
            f"--- {doc.get('metadata', {}).get('title', 'API')} ---\n{doc.get('content', '')[:500]}"
            for doc in retrieved_context[:3]
        ])
        
        try:
            result = self.chain.invoke({
                "user_query": user_query,
                "current_response": current_response[:1500],
                "context": context_text
            })
            
            return {"enhancement": result}
            
        except Exception as e:
            return {"enhancement": None}


class MultiAgentCoordinator:
    """
    Coordinates multiple specialized agents for comprehensive context analysis.
    Similar to how ChatGPT uses multiple specialized agents.
    """
    
    def __init__(self):
        # Initialize all specialized agents
        self.context_analyzer = ContextAnalyzerAgent()
        self.correctness_validator = CorrectnessValidatorAgent()
        self.completeness_checker = CompletenessCheckerAgent()
        self.response_enhancer = ResponseEnhancerAgent()
    
    def analyze_with_agents(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run all agents to analyze and validate the context.
        Returns comprehensive analysis results.
        """
        
        results = {
            "agent_results": {},
            "final_analysis": {}
        }
        
        # 1. Context Analysis
        analysis_result = self.context_analyzer.invoke(state)
        results["agent_results"]["context_analyzer"] = analysis_result
        
        # 2. Correctness Validation
        validation_result = self.correctness_validator.invoke(state)
        results["agent_results"]["correctness_validator"] = validation_result
        
        # 3. Completeness Check
        completeness_result = self.completeness_checker.invoke(state)
        results["agent_results"]["completeness_checker"] = completeness_result
        
        # 4. Response Enhancement
        enhancement_result = self.response_enhancer.invoke(state)
        results["agent_results"]["response_enhancer"] = enhancement_result
        
        # Compile final analysis
        results["final_analysis"] = self._compile_final_analysis(results["agent_results"])
        
        return results
    
    def _compile_final_analysis(self, agent_results: Dict[str, Any]) -> Dict[str, Any]:
        """Compile results from all agents into a final analysis"""
        
        # Get individual results
        context_analysis = agent_results.get("context_analyzer", {}).get("analysis", {})
        validation = agent_results.get("correctness_validator", {}).get("validation", {})
        completeness = agent_results.get("completeness_checker", {}).get("completeness_check", {})
        enhancement = agent_results.get("response_enhancer", {}).get("enhancement", {})
        
        # Calculate overall score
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
        
        return {
            "overall_score": overall_score,
            "context_quality": context_analysis.get("completeness_score", 0),
            "correctness": "valid" if validation.get("is_correct") else "needs_correction",
            "completeness": completeness.get("completeness", "unknown"),
            "has_enhancements": enhancement is not None,
            "missing_info": context_analysis.get("missing_info", []),
            "errors": validation.get("errors", []),
            "warnings": validation.get("warnings", []),
            "suggested_follow_ups": context_analysis.get("suggested_follow_ups", []),
            "follow_up_needed": completeness.get("follow_up_needed", "no")
        }


# Singleton instance
multi_agent_coordinator = MultiAgentCoordinator()
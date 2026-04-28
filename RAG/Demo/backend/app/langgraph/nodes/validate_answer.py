"""Validate Answer Node - Check if generated test cases are hallucinated"""

import os
from typing import Dict, Any
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser


class ValidateAnswerNode:
    """Node responsible for validating generated test cases against source docs"""
    
    def __init__(self):
        # Initialize LLM for validation
        groq_api_key = os.getenv("GROQ_API_KEY", "")
        self.llm = ChatGroq(
            model="mixtral-8x7b-32768",
            groq_api_key=groq_api_key,
            temperature=0
        )
        
        self.validate_prompt = ChatPromptTemplate.from_template(
            """You are a hallucination detector for API test cases. Your task is to verify
            that generated test cases are actually grounded in the provided Swagger documentation.

            USER QUERY: {user_query}

            SOURCE API DOCUMENTATION:
            {context}

            GENERATED TEST CASES:
            {test_cases}

            For each test case, verify:
            1. Does the endpoint exist in the source documentation?
            2. Is the HTTP method correct for that endpoint?
            3. Are the parameters valid for that endpoint?
            4. Is the expected status code appropriate?

            Respond with ONLY a JSON object (no other text):
            {{
                "validation_result": "valid" | "hallucinated" | "needs_revision",
                "validation_reason": "Explanation of the validation result",
                "validated_test_cases": [
                    {{
                        "original": "test case name",
                        "status": "valid" | "invalid" | "modified",
                        "reason": "why this status was given",
                        "correction": "modified test case if needed" (optional)
                    }}
                ],
                "hallucinated_endpoints": ["list of endpoints that don't exist in docs"],
                "missing_from_docs": ["test case elements not found in documentation"]
            }}

            Guidelines:
            - "valid": All test cases are fully grounded in the documentation
            - "hallucinated": Test cases reference non-existent endpoints or methods
            - "needs_revision": Some test cases need modification to match docs
            """
        )
        
        self.chain = self.validate_prompt | self.llm | StrOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate the generated test cases"""
        
        user_query = state.get("user_query", "")
        retrieved_context = state.get("retrieved_context", [])
        generated_test_cases = state.get("generated_test_cases", [])
        validation_attempts = state.get("validation_attempts", 0)
        
        if not generated_test_cases:
            return {
                "validation_result": "needs_revision",
                "validation_reason": "No test cases to validate"
            }
        
        # Limit validation attempts
        if validation_attempts >= 2:
            return {
                "validation_result": "needs_revision",
                "validation_reason": "Max validation attempts reached"
            }
        
        try:
            # Format context for validation
            context_text = "\n\n".join([
                f"--- API: {doc.get('metadata', {}).get('title', 'Unknown')} ---\n{doc.get('content', '')}"
                for doc in retrieved_context
            ])
            
            # Format test cases
            import json
            test_cases_text = json.dumps(generated_test_cases, indent=2)
            
            # Run validation
            result = self.chain.invoke({
                "user_query": user_query,
                "context": context_text,
                "test_cases": test_cases_text
            })
            
            # Parse the JSON response
            try:
                json_start = result.find('{')
                json_end = result.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    validation = json.loads(result[json_start:json_end])
                else:
                    validation = {"validation_result": "needs_revision", "validation_reason": "Parse error"}
            except json.JSONDecodeError:
                validation = {"validation_result": "needs_revision", "validation_reason": "JSON parse error"}
            
            return {
                "validation_result": validation.get("validation_result", "needs_revision"),
                "validation_reason": validation.get("validation_reason", "Validation completed"),
                "validation_attempts": validation_attempts + 1
            }
            
        except Exception as e:
            return {
                "validation_result": "needs_revision",
                "validation_reason": f"Validation error: {str(e)}",
                "validation_attempts": validation_attempts + 1
            }


# Singleton instance
validate_answer_node = ValidateAnswerNode()
"""Generate Node - Create Test Cases from retrieved context"""

import os
from typing import Dict, Any, List
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser


class GenerateNode:
    """Node responsible for generating test cases from API documentation"""
    
    def __init__(self):
        # Initialize LLM for test case generation
        groq_api_key = os.getenv("GROQ_API_KEY", "")
        self.llm = ChatGroq(
            model="mixtral-8x7b-32768",
            groq_api_key=groq_api_key,
            temperature=0.2
        )
        
        self.generate_prompt = ChatPromptTemplate.from_template(
            """You are an API test case generator. Based on the Swagger/OpenAPI documentation,
            generate comprehensive test cases.

            USER QUERY: {user_query}

            API DOCUMENTATION CONTEXT:
            {context}

            Generate test cases that:
            1. Cover the main API endpoints mentioned in the documentation
            2. Include both positive and negative test scenarios
            3. Specify HTTP methods, paths, parameters, and expected responses
            4. Are realistic and based on actual API specifications

            Respond with ONLY a JSON array (no other text):
            [
                {{
                    "name": "Test case name",
                    "description": "What this test case validates",
                    "endpoint": "/api/path",
                    "method": "GET|POST|PUT|DELETE|PATCH",
                    "parameters": {{"param1": "value1"}},
                    "expected_status": 200,
                    "request_body": {{}} (optional, for POST/PUT)
                }}
            ]

            Generate 3-7 test cases maximum. Focus on quality over quantity.
            """
        )
        
        self.chain = self.generate_prompt | self.llm | StrOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate test cases from the context"""
        
        user_query = state.get("user_query", "")
        retrieved_context = state.get("retrieved_context", [])
        
        if not retrieved_context:
            return {
                "generated_test_cases": [],
                "error_message": "No context available to generate test cases"
            }
        
        try:
            # Format context for test case generation
            context_text = "\n\n".join([
                f"--- API: {doc.get('metadata', {}).get('title', 'Unknown')} ---\n{doc.get('content', '')}"
                for doc in retrieved_context
            ])
            
            # Run test case generation
            result = self.chain.invoke({
                "user_query": user_query,
                "context": context_text
            })
            
            # Parse the JSON response
            import json
            test_cases = []
            try:
                json_start = result.find('[')
                json_end = result.rfind(']') + 1
                if json_start >= 0 and json_end > json_start:
                    test_cases = json.loads(result[json_start:json_end])
                else:
                    # Try to find array in the result
                    test_cases = []
            except json.JSONDecodeError:
                test_cases = []
            
            return {
                "generated_test_cases": test_cases
            }
            
        except Exception as e:
            return {
                "generated_test_cases": [],
                "error_message": f"Generation error: {str(e)}"
            }


# Singleton instance
generate_node = GenerateNode()
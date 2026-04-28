"""Grade Context Node - Validate if retrieved data matches user query"""

import os
from typing import Dict, Any
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser


class GradeContextNode:
    """Node responsible for grading the relevance of retrieved context"""
    
    def __init__(self):
        # Initialize LLM for grading
        groq_api_key = os.getenv("GROQ_API_KEY", "")
        self.llm = ChatGroq(
            model="mixtral-8x7b-32768",
            groq_api_key=groq_api_key,
            temperature=0
        )
        
        self.grading_prompt = ChatPromptTemplate.from_template(
            """You are an API documentation grader. Your task is to evaluate whether 
            the retrieved Swagger/OpenAPI documentation is relevant to the user's query.

            USER QUERY: {user_query}

            RETRIEVED CONTEXT:
            {context}

            Evaluate the retrieved context and determine if it contains:
            1. The API endpoints mentioned or implied in the query
            2. The request parameters required for those endpoints
            3. The response schemas that would answer the query
            4. Any authentication/authorization requirements

            Respond with ONLY a JSON object (no other text):
            {{
                "grade": "useful" | "partial" | "poor",
                "reason": "Brief explanation of why you gave this grade",
                "matched_endpoints": ["list of API paths that match the query"],
                "missing_info": ["list of important information that's missing"]
            }}

            Guidelines:
            - "useful": The context contains all or most of the needed API information
            - "partial": The context contains some relevant info but is missing key details
            - "poor": The context does not contain relevant API information for the query
            """
        )
        
        self.chain = self.grading_prompt | self.llm | StrOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Grade the retrieved context"""
        
        user_query = state.get("user_query", "")
        retrieved_context = state.get("retrieved_context", [])
        
        if not retrieved_context:
            return {
                "grade_result": "poor",
                "grade_reason": "No context retrieved to evaluate"
            }
        
        try:
            # Format context for grading
            context_text = "\n\n".join([
                f"--- Document {i+1} ---\n{doc.get('content', '')[:1500]}"
                for i, doc in enumerate(retrieved_context)
            ])
            
            # Run grading
            result = self.chain.invoke({
                "user_query": user_query,
                "context": context_text
            })
            
            # Parse the JSON response
            import json
            try:
                # Try to extract JSON from the response
                json_start = result.find('{')
                json_end = result.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    grading = json.loads(result[json_start:json_end])
                else:
                    grading = {"grade": "partial", "reason": result[:200]}
            except json.JSONDecodeError:
                grading = {"grade": "partial", "reason": "Could not parse grading result"}
            
            return {
                "grade_result": grading.get("grade", "partial"),
                "grade_reason": grading.get("reason", "Grading completed"),
            }
            
        except Exception as e:
            return {
                "grade_result": "partial",
                "grade_reason": f"Grading error: {str(e)}"
            }


# Singleton instance
grade_context_node = GradeContextNode()
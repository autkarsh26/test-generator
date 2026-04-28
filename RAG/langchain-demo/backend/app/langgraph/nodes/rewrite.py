"""Rewrite Node - Improve query to better match Swagger documentation"""

import os
from typing import Dict, Any
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser


class RewriteNode:
    """Node responsible for rewriting user query to better match Swagger docs"""
    
    def __init__(self):
        # Initialize LLM for rewriting
        groq_api_key = os.getenv("GROQ_API_KEY", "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")
        self.llm = ChatGroq(
            model="mixtral-8x7b-32768",
            groq_api_key=groq_api_key,
            temperature=0.3
        )
        
        self.rewrite_prompt = ChatPromptTemplate.from_template(
            """You are a query rewriting agent for API documentation search.

            The original user query did not retrieve relevant Swagger/OpenAPI documentation.
            Your task is to rewrite the query to better match common API documentation patterns.

            ORIGINAL QUERY: {user_query}

            GRADE RESULT: {grade_result}
            GRADE REASON: {grade_reason}

            RETRIEVED CONTEXT (for reference):
            {context}

            Rewrite the query to:
            1. Use proper HTTP method names (GET, POST, PUT, DELETE, PATCH)
            2. Include common API path patterns (e.g., /users, /orders, /products)
            3. Mention specific parameters or data models if applicable
            4. Be more specific about what API information is needed

            Respond with ONLY a JSON object (no other text):
            {{
                "rewritten_query": "Your improved search query",
                "reason": "Brief explanation of how you improved the query"
            }}
            """
        )
        
        self.chain = self.rewrite_prompt | self.llm | StrOutputParser()
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Rewrite the user query for better retrieval"""
        
        user_query = state.get("user_query", "")
        grade_result = state.get("grade_result", "")
        grade_reason = state.get("grade_reason", "")
        retrieved_context = state.get("retrieved_context", [])
        
        # Only rewrite if grade is poor
        if grade_result != "poor":
            return {"rewritten_query": None}
        
        try:
            # Format context for reference
            context_text = "\n\n".join([
                f"--- Document {i+1} ---\n{doc.get('content', '')[:500]}"
                for i, doc in enumerate(retrieved_context[:3])
            ])
            
            # Run rewriting
            result = self.chain.invoke({
                "user_query": user_query,
                "grade_result": grade_result,
                "grade_reason": grade_reason,
                "context": context_text
            })
            
            # Parse the JSON response
            import json
            try:
                json_start = result.find('{')
                json_end = result.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    rewrite_result = json.loads(result[json_start:json_end])
                else:
                    rewrite_result = {"rewritten_query": user_query, "reason": "No rewrite possible"}
            except json.JSONDecodeError:
                rewrite_result = {"rewritten_query": user_query, "reason": "Parse error"}
            
            return {
                "rewritten_query": rewrite_result.get("rewritten_query", user_query),
            }
            
        except Exception as e:
            return {
                "rewritten_query": user_query,
                "error_message": f"Rewrite error: {str(e)}"
            }


# Singleton instance
rewrite_node = RewriteNode()
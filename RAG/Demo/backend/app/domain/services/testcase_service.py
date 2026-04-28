# """Test case service for test case generation."""

# from typing import List, Dict, Any, Optional
# from datetime import datetime
# import uuid

# from app.core.exceptions import LLMException
# from app.domain.models.testcase import (
#     TestCase,
#     TestCaseCreate,
#     TestCaseGenerationRequest
# )


# class TestCaseService:
#     """Service for handling test case operations."""
    
#     def __init__(self):
#         self.llm_provider = None
#         self.retrieval_service = None
    
#     async def generate_test_cases(
#         self,
#         request: TestCaseGenerationRequest
#     ) -> List[TestCase]:
#         """
#         Generate test cases based on a query.
        
#         Args:
#             request: Test case generation request
            
#         Returns:
#             List of generated test cases
#         """
#         if not self.llm_provider:
#             raise LLMException("LLM provider not configured")
        
#         # Retrieve relevant context
#         context = ""
#         if self.retrieval_service:
#             context = await self.retrieval_service.get_relevant_context(
#                 request.query,
#                 max_tokens=3000
#             )
        
#         # Build prompt for test case generation
#         prompt = self._build_test_case_prompt(request, context)
        
#         # Generate test cases using LLM
#         try:
#             response = await self.llm_provider.generate(prompt)
#             test_cases = self._parse_llm_response(response, request.test_types)
#             return test_cases
#         except Exception as e:
#             raise LLMException(f"Failed to generate test cases: {str(e)}")
    
#     def _build_test_case_prompt(
#         self,
#         request: TestCaseGenerationRequest,
#         context: str
#     ) -> str:
#         """Build prompt for test case generation."""
#         # TODO: Load from prompts directory
#         return f"""
# Based on the following API documentation context:
# {context}

# Generate {request.count} test cases for: {request.query}

# For each test case, provide:
# - name: Test case name
# - description: Test case description
# - endpoint: API endpoint
# - method: HTTP method
# - request_body: Request body (if applicable)
# - expected_response: Expected response status and body
# - headers: Required headers
# - params: Query parameters
# - test_type: {', '.join(request.test_types)}

# Return as JSON array.
# """
    
#     def _parse_llm_response(
#         self,
#         response: str,
#         test_types: List[str]
#     ) -> List[TestCase]:
#         """Parse LLM response into test case objects."""
#         # TODO: Implement proper JSON parsing
#         test_cases = []
        
#         for i, test_type in enumerate(test_types):
#             test_case = TestCase(
#                 id=f"tc_{uuid.uuid4().hex[:8]}",
#                 name=f"Test Case {i+1}",
#                 description=f"Generated test case for {test_type}",
#                 endpoint="/api/example",
#                 method="GET",
#                 test_type=test_type
#             )
#             test_cases.append(test_case)
        
#         return test_cases
    
#     async def get_test_case(self, test_case_id: str) -> Optional[TestCase]:
#         """
#         Get a test case by ID.
        
#         Args:
#             test_case_id: Test case ID
            
#         Returns:
#             Test case if found, None otherwise
#         """
#         # TODO: Implement retrieval
#         return None
    
#     async def update_test_case(
#         self,
#         test_case_id: str,
#         data: Dict[str, Any]
#     ) -> Optional[TestCase]:
#         """
#         Update a test case.
        
#         Args:
#             test_case_id: Test case ID
#             data: Update data
            
#         Returns:
#             Updated test case if found, None otherwise
#         """
#         # TODO: Implement update
#         return None
    
#     async def delete_test_case(self, test_case_id: str) -> bool:
#         """
#         Delete a test case.
        
#         Args:
#             test_case_id: Test case ID
            
#         Returns:
#             True if deleted, False otherwise
#         """
#         # TODO: Implement deletion
#         return True
    
#     async def export_test_cases(
#         self,
#         test_case_ids: List[str],
#         format: str = "json"
#     ) -> Dict[str, Any]:
#         """
#         Export test cases to a specific format.
        
#         Args:
#             test_case_ids: List of test case IDs
#             format: Export format (json/excel/postman)
            
#         Returns:
#             Exported test cases
#         """
#         # TODO: Implement export
#         return {
#             "format": format,
#             "test_cases": []
#         }

"""Test case service for test case generation."""

from typing import List, Dict, Any, Optional
import uuid
import json
import re

from app.core.exceptions import LLMException
from app.domain.models.testcase import (
    TestCase,
    TestCaseGenerationRequest
)

from app.infrastructure.llm.ollama_provider import OllamaProvider
from app.config.settings import settings


class TestCaseService:
    """Service for handling test case generation."""

    def __init__(self):
        # Auto load configured LLM
        if settings.llm_provider == "ollama":
            self.llm_provider = OllamaProvider()
        else:
            self.llm_provider = OllamaProvider()

        self.retrieval_service = None

    async def generate_test_cases(
        self,
        request: TestCaseGenerationRequest
    ) -> List[TestCase]:

        context = ""

        prompt = self._build_test_case_prompt(request, context)

        try:
            response = self.llm_provider.generate(prompt)
            return self._parse_llm_response(response, request.test_types)

        except Exception as e:
            raise LLMException(f"Failed to generate test cases: {str(e)}")

    def _build_test_case_prompt(
        self,
        request: TestCaseGenerationRequest,
        context: str
    ) -> str:

        return f"""
You are a Senior QA Automation Engineer.

Generate {request.count} API test cases for:

{request.query}

Include:
- Positive cases
- Negative cases
- Boundary cases
- Validation cases
- Security cases

Return readable structured list.
"""

    def _parse_llm_response(
        self,
        response: str,
        test_types: List[str]
    ) -> List[TestCase]:

        return [
            TestCase(
                id=f"tc_{uuid.uuid4().hex[:8]}",
                name="AI Generated Test Cases",
                description=response,
                endpoint="/generated",
                method="POST",
                test_type="functional"
            )
        ]

    async def get_test_case(self, test_case_id: str):
        return None

    async def update_test_case(self, test_case_id: str, data: Dict[str, Any]):
        return None

    async def delete_test_case(self, test_case_id: str):
        return True

    async def export_test_cases(self, test_case_ids: List[str], format: str = "json"):
        return {
            "format": format,
            "test_cases": []
        }
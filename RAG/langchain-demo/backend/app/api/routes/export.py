"""Export routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from pydantic import BaseModel

from app.domain.services.testcase_service import TestCaseService
from app.api.dependencies import get_current_user
from app.domain.models.user import User


router = APIRouter(prefix="/export", tags=["Export"])


class ExportRequest(BaseModel):
    """Request model for export."""
    test_case_ids: List[str]
    format: str = "json"


@router.post("/testcases")
async def export_test_cases(
    request: ExportRequest,
    current_user: User = Depends(get_current_user)
):
    """Export test cases to a specific format."""
    testcase_service = TestCaseService()
    
    try:
        result = await testcase_service.export_test_cases(
            request.test_case_ids,
            request.format
        )
        
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/formats")
async def get_export_formats():
    """Get available export formats."""
    return {
        "formats": [
            {"id": "json", "name": "JSON", "description": "Export as JSON file"},
            {"id": "excel", "name": "Excel", "description": "Export as Excel file"},
            {"id": "postman", "name": "Postman Collection", "description": "Export as Postman collection"},
            {"id": "yaml", "name": "YAML", "description": "Export as YAML file"}
        ]
    }
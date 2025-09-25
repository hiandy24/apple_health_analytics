from pydantic import BaseModel
from typing import List, Optional

class UploadResponse(BaseModel):
    """Response model for file upload"""
    task_id: str
    message: str

class RecordTypeResponse(BaseModel):
    """Response model for record types"""
    record_types: List[str]

class AnalysisRequest(BaseModel):
    """Request model for health data analysis"""
    task_id: str
    record_type: str
    aggregation_method: str = "sum"

class AnalysisResponse(BaseModel):
    """Response model for health data analysis"""
    task_id: str
    record_type: str
    csv_url: str
    plot_url: str
    summary: dict

class ErrorResponse(BaseModel):
    """Error response model"""
    detail: str
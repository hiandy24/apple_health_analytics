from fastapi import APIRouter, UploadFile, File, HTTPException, status, Query
from fastapi.responses import FileResponse
import os
import uuid
from pathlib import Path
from typing import List
from ..utils.file_utils import extract_zip, is_allowed_file, get_file_size
from ..utils.task_manager import task_manager
from ..config import UPLOAD_DIR, OUTPUT_DIR, MAX_FILE_SIZE
from ..services.health_analyzer import HealthDataAnalyzer
from ..models.schemas import *

router = APIRouter()

@router.post("/upload", response_model=UploadResponse, summary="Upload Health Data")
async def upload_health_data(
    file: UploadFile = File(...),
    retention_hours: int = Query(24, ge=1, le=168, description="Data retention time (hours), default 24 hours, maximum 168 hours (7 days)")
):
    """
    Upload Apple Health data archive
    
    - **file**: ZIP format Apple Health export file
    - **retention_hours**: Data retention time (hours), default 24 hours, maximum 168 hours (7 days)
    """
    # Check file type
    if not is_allowed_file(file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only ZIP files are supported"
        )
    
    # Save uploaded file
    file_path = UPLOAD_DIR / file.filename
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    # Check file size
    if get_file_size(file_path) > MAX_FILE_SIZE:
        os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds limit (100MB)"
        )
    
    # Extract file
    task_id = str(uuid.uuid4())
    extract_dir = UPLOAD_DIR / task_id
    export_xml_path = extract_zip(file_path, extract_dir)
    
    if not export_xml_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="export.xml file not found in the archive"
        )
    
    # Create task record
    task_manager.create_task(str(export_xml_path), retention_hours, task_id=task_id)
    
    # Delete original ZIP file to save space
    os.remove(file_path)
    
    return UploadResponse(
        task_id=task_id,
        message=f"File uploaded and extracted successfully, data will be automatically deleted after {retention_hours} hours"
    )

@router.get("/record-types/{task_id}", response_model=RecordTypeResponse, summary="Get Record Types")
async def get_record_types(task_id: str):
    """
    Get available record types
    
    - **task_id**: Task ID returned when uploading file
    """
    # Verify task exists and has not expired
    task_info = task_manager.get_task_info(task_id)
    if not task_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task ID does not exist or has expired"
        )
    
    xml_path = task_info['xml_path']
    analyzer = HealthDataAnalyzer(xml_path)
    record_types = analyzer.get_all_record_types()
    
    if not record_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to parse record types"
        )
    
    return RecordTypeResponse(record_types=record_types)

@router.post("/analyze", response_model=AnalysisResponse, summary="Analyze Health Data")
async def analyze_health_data(request: AnalysisRequest):
    """
    Analyze specified record type data
    
    - **task_id**: Task ID returned when uploading file
    - **record_type**: Record type to analyze
    - **aggregation_method**: Aggregation method (sum, mean, max, min, last)
    """
    # Verify task exists and has not expired
    task_info = task_manager.get_task_info(request.task_id)
    if not task_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task ID does not exist or has expired"
        )
    
    xml_path = task_info['xml_path']
    analyzer = HealthDataAnalyzer(xml_path)
    
    # Update task status
    task_manager.update_task_status(request.task_id, "analyzing")
    
    # Perform analysis
    result = analyzer.analyze_metric(
        record_type=request.record_type,
        aggregation_method=request.aggregation_method,
        output_dir=str(OUTPUT_DIR)
    )
    
    # Update task status
    task_manager.update_task_status(request.task_id, "completed")
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    # Generate URLs
    csv_filename = os.path.basename(result["csv_path"])
    plot_filename = os.path.basename(result["plot_path"])
    
    csv_url = f"/static/csv/{csv_filename}"
    plot_url = f"/static/plot/{plot_filename}"
    
    return AnalysisResponse(
        task_id=result["task_id"],
        record_type=result["record_type"],
        csv_url=csv_url,
        plot_url=plot_url,
        summary=result["summary"]
    )

@router.get("/static/csv/{filename}")
async def get_csv_file(filename: str):
    """
    Get CSV file
    """
    # Extract task ID from filename
    # Assuming filename format: stepcount_data_{task_id}.csv
    parts = filename.split('_')
    if len(parts) < 3:
        raise HTTPException(status_code=404, detail="File not found")
    
    task_id = parts[-1].replace('.csv', '')
    
    # Verify task exists and has not expired
    task_info = task_manager.get_task_info(task_id)
    if not task_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task ID does not exist or has expired"
        )
    
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(path=file_path, media_type='text/csv', filename=filename)

@router.get("/static/plot/{filename}")
async def get_plot_file(filename: str):
    """
    Get plot file
    """
    # Extract task ID from filename
    # Assuming filename format: stepcount_plot_{task_id}.png
    parts = filename.split('_')
    if len(parts) < 3:
        raise HTTPException(status_code=404, detail="File not found")
    
    task_id = parts[-1].replace('.png', '')
    
    # Verify task exists and has not expired
    task_info = task_manager.get_task_info(task_id)
    if not task_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task ID does not exist or has expired"
        )
    
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(path=file_path, media_type='image/png', filename=filename)
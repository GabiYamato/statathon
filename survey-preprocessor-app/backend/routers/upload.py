"""
Upload router for handling CSV/Excel file uploads and schema processing
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional, Dict, Any
import pandas as pd
import json
import os
from datetime import datetime

from utils.file_handler import FileHandler
from utils.schema_handler import SchemaHandler

router = APIRouter()

# Global storage for session data (in production, use Redis or database)
SESSION_DATA = {}

@router.post("/upload")
async def upload_dataset(
    dataset: UploadFile = File(...),
    schema: Optional[UploadFile] = File(None),
    session_id: str = Form(...)
):
    """
    Upload dataset (CSV/Excel) and optional schema JSON
    Returns auto-detected schema and data preview
    """
    try:
        # Validate file types
        if not dataset.filename.endswith(('.csv', '.xlsx', '.xls')):
            raise HTTPException(status_code=400, detail="Only CSV and Excel files are supported")
        
        # Read and parse the dataset
        file_handler = FileHandler()
        df = await file_handler.read_file(dataset)
        
        # Process schema if provided
        schema_data = None
        if schema:
            schema_content = await schema.read()
            try:
                schema_data = json.loads(schema_content.decode('utf-8'))
            except json.JSONDecodeError:
                raise HTTPException(status_code=400, detail="Invalid JSON schema format")
        
        # Auto-detect schema
        schema_handler = SchemaHandler()
        detected_schema = schema_handler.detect_schema(df)
        
        # Merge with provided schema if available
        if schema_data:
            final_schema = schema_handler.merge_schemas(detected_schema, schema_data)
        else:
            final_schema = detected_schema
        
        # Store session data
        SESSION_DATA[session_id] = {
            "original_data": df,
            "current_data": df.copy(),
            "schema": final_schema,
            "upload_timestamp": datetime.now().isoformat(),
            "filename": dataset.filename,
            "processing_log": [
                {
                    "step": "upload",
                    "timestamp": datetime.now().isoformat(),
                    "details": f"Uploaded {dataset.filename} with {len(df)} rows and {len(df.columns)} columns"
                }
            ]
        }
        
        # Generate data preview
        preview_data = df.head(10).to_dict('records')
        
        return {
            "status": "success",
            "message": "Dataset uploaded successfully",
            "session_id": session_id,
            "dataset_info": {
                "filename": dataset.filename,
                "rows": len(df),
                "columns": len(df.columns),
                "size_mb": round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2)
            },
            "schema": final_schema,
            "preview": preview_data,
            "column_names": df.columns.tolist()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing upload: {str(e)}")

@router.post("/schema/update")
async def update_schema(session_id: str, updated_schema: Dict[str, Any]):
    """
    Update schema for a session with user modifications
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Update schema
        SESSION_DATA[session_id]["schema"] = updated_schema
        SESSION_DATA[session_id]["processing_log"].append({
            "step": "schema_update",
            "timestamp": datetime.now().isoformat(),
            "details": "Schema updated by user"
        })
        
        return {
            "status": "success",
            "message": "Schema updated successfully",
            "schema": updated_schema
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating schema: {str(e)}")

@router.get("/session/{session_id}")
async def get_session_info(session_id: str):
    """
    Get current session information and data status
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        df = session["current_data"]
        
        return {
            "status": "success",
            "session_info": {
                "filename": session["filename"],
                "upload_timestamp": session["upload_timestamp"],
                "current_rows": len(df),
                "current_columns": len(df.columns),
                "schema": session["schema"],
                "processing_steps": len(session["processing_log"])
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving session: {str(e)}")

@router.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """
    Clean up session data
    """
    try:
        if session_id in SESSION_DATA:
            del SESSION_DATA[session_id]
            return {"status": "success", "message": "Session deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail="Session not found")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting session: {str(e)}")

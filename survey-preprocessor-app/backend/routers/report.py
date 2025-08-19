"""
Report router for generating automated reports
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from datetime import datetime
import os

from utils.reports import ReportGenerator
from routers.upload import SESSION_DATA

router = APIRouter()

class ReportRequest(BaseModel):
    session_id: str
    report_type: str = "comprehensive"  # comprehensive, summary, diagnostic
    output_format: str = "html"  # html, pdf
    include_visualizations: bool = True
    include_raw_data: bool = False
    custom_sections: Optional[List[str]] = None

class ReportResponse(BaseModel):
    status: str
    message: str
    session_id: str
    report_path: str
    report_url: str
    generation_time: float

@router.post("/report/generate", response_model=ReportResponse)
async def generate_report(request: ReportRequest):
    """
    Generate comprehensive preprocessing report
    """
    try:
        if request.session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[request.session_id]
        df = session["current_data"]
        schema = session["schema"]
        processing_log = session["processing_log"]
        
        # Initialize report generator
        report_generator = ReportGenerator()
        
        start_time = datetime.now()
        
        # Generate report based on type
        if request.report_type == "comprehensive":
            report_path = await report_generator.generate_comprehensive_report(
                df, schema, processing_log, request.output_format, 
                request.include_visualizations, request.include_raw_data
            )
        elif request.report_type == "summary":
            report_path = await report_generator.generate_summary_report(
                df, schema, processing_log, request.output_format
            )
        elif request.report_type == "diagnostic":
            report_path = await report_generator.generate_diagnostic_report(
                df, schema, processing_log, request.output_format
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported report type: {request.report_type}")
        
        generation_time = (datetime.now() - start_time).total_seconds()
        
        # Generate URL for accessing the report
        report_filename = os.path.basename(report_path)
        report_url = f"/api/v1/report/download/{request.session_id}/{report_filename}"
        
        # Update session with report info
        session["reports"] = session.get("reports", [])
        session["reports"].append({
            "type": request.report_type,
            "format": request.output_format,
            "path": report_path,
            "filename": report_filename,
            "generated_at": datetime.now().isoformat(),
            "generation_time": generation_time
        })
        
        session["processing_log"].append({
            "step": "report_generation",
            "timestamp": datetime.now().isoformat(),
            "details": f"Generated {request.report_type} report in {request.output_format} format",
            "report_path": report_path
        })
        
        return ReportResponse(
            status="success",
            message="Report generated successfully",
            session_id=request.session_id,
            report_path=report_path,
            report_url=report_url,
            generation_time=generation_time
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating report: {str(e)}")

@router.get("/report/download/{session_id}/{filename}")
async def download_report(session_id: str, filename: str):
    """
    Download generated report
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        reports = session.get("reports", [])
        
        # Find the requested report
        report_info = None
        for report in reports:
            if report["filename"] == filename:
                report_info = report
                break
        
        if not report_info:
            raise HTTPException(status_code=404, detail="Report not found")
        
        report_path = report_info["path"]
        
        if not os.path.exists(report_path):
            raise HTTPException(status_code=404, detail="Report file not found on disk")
        
        # Determine media type
        media_type = "application/pdf" if filename.endswith(".pdf") else "text/html"
        
        return FileResponse(
            path=report_path,
            filename=filename,
            media_type=media_type
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error downloading report: {str(e)}")

@router.get("/report/list/{session_id}")
async def list_reports(session_id: str):
    """
    List all generated reports for a session
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        reports = session.get("reports", [])
        
        # Add download URLs to each report
        reports_with_urls = []
        for report in reports:
            report_with_url = report.copy()
            report_with_url["download_url"] = f"/api/v1/report/download/{session_id}/{report['filename']}"
            reports_with_urls.append(report_with_url)
        
        return {
            "status": "success",
            "session_id": session_id,
            "reports": reports_with_urls,
            "total_reports": len(reports)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing reports: {str(e)}")

@router.post("/report/template")
async def create_custom_template(session_id: str, template_config: Dict[str, Any]):
    """
    Create custom report template
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        report_generator = ReportGenerator()
        template_path = await report_generator.create_custom_template(template_config)
        
        return {
            "status": "success",
            "message": "Custom template created",
            "template_path": template_path
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating template: {str(e)}")

@router.get("/report/preview/{session_id}")
async def preview_report(session_id: str, report_type: str = "summary"):
    """
    Preview report content without generating full report
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        df = session["current_data"]
        schema = session["schema"]
        processing_log = session["processing_log"]
        
        report_generator = ReportGenerator()
        preview_content = await report_generator.generate_preview(df, schema, processing_log, report_type)
        
        return {
            "status": "success",
            "session_id": session_id,
            "preview": preview_content
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating preview: {str(e)}")

@router.delete("/report/{session_id}/{filename}")
async def delete_report(session_id: str, filename: str):
    """
    Delete a generated report
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        reports = session.get("reports", [])
        
        # Find and remove the report
        report_to_remove = None
        for i, report in enumerate(reports):
            if report["filename"] == filename:
                report_to_remove = i
                break
        
        if report_to_remove is None:
            raise HTTPException(status_code=404, detail="Report not found")
        
        # Remove file from disk
        report_path = reports[report_to_remove]["path"]
        if os.path.exists(report_path):
            os.remove(report_path)
        
        # Remove from session
        del reports[report_to_remove]
        session["reports"] = reports
        
        return {
            "status": "success",
            "message": f"Report {filename} deleted successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting report: {str(e)}")

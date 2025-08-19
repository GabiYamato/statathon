"""
Weights router for applying design weights and computing weighted statistics
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from datetime import datetime

from services.weights import WeightsService
from routers.upload import SESSION_DATA

router = APIRouter()

class WeightsRequest(BaseModel):
    session_id: str
    weight_column: Optional[str] = None
    weight_method: str = "design_weights"  # design_weights, post_stratification, raking
    target_variables: Optional[List[str]] = None
    population_totals: Optional[Dict[str, float]] = None
    compute_margins: bool = True

class WeightsResponse(BaseModel):
    status: str
    message: str
    session_id: str
    weights_summary: Dict[str, Any]
    weighted_statistics: Dict[str, Any]
    unweighted_statistics: Dict[str, Any]
    margins_of_error: Optional[Dict[str, Any]] = None

@router.post("/weights/apply", response_model=WeightsResponse)
async def apply_weights(request: WeightsRequest):
    """
    Apply design weights and compute weighted statistics
    """
    try:
        if request.session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[request.session_id]
        df = session["current_data"].copy()
        schema = session["schema"]
        
        # Initialize weights service
        weights_service = WeightsService()
        
        # Apply weights based on method
        if request.weight_method == "design_weights":
            if not request.weight_column:
                # Try to auto-detect weight column
                weight_col = weights_service.detect_weight_column(df, schema)
                if not weight_col:
                    raise HTTPException(status_code=400, detail="No weight column specified or detected")
                request.weight_column = weight_col
            
            # Apply design weights
            weights_summary = await weights_service.apply_design_weights(
                df, request.weight_column, schema
            )
            
        elif request.weight_method == "post_stratification":
            # Apply post-stratification weights
            if not request.target_variables or not request.population_totals:
                raise HTTPException(status_code=400, detail="Target variables and population totals required for post-stratification")
            
            weights_summary = await weights_service.apply_post_stratification(
                df, request.target_variables, request.population_totals, schema
            )
            
        elif request.weight_method == "raking":
            # Apply raking (iterative proportional fitting)
            if not request.target_variables or not request.population_totals:
                raise HTTPException(status_code=400, detail="Target variables and population totals required for raking")
            
            weights_summary = await weights_service.apply_raking(
                df, request.target_variables, request.population_totals, schema
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported weight method: {request.weight_method}")
        
        # Compute weighted and unweighted statistics
        numeric_columns = [col for col, info in schema.get("columns", {}).items() 
                          if info.get("data_type") == "numeric" and col != request.weight_column]
        
        weighted_stats = await weights_service.compute_weighted_statistics(
            df, numeric_columns, weights_summary.get("weights_column", request.weight_column)
        )
        
        unweighted_stats = await weights_service.compute_unweighted_statistics(
            df, numeric_columns
        )
        
        # Compute margins of error if requested
        margins_of_error = None
        if request.compute_margins:
            margins_of_error = await weights_service.compute_margins_of_error(
                df, numeric_columns, weights_summary.get("weights_column", request.weight_column)
            )
        
        # Update session
        session["weights_applied"] = True
        session["weights_method"] = request.weight_method
        session["weights_column"] = weights_summary.get("weights_column", request.weight_column)
        
        session["processing_log"].append({
            "step": "weights_application",
            "timestamp": datetime.now().isoformat(),
            "details": f"Applied {request.weight_method} weights",
            "weight_column": weights_summary.get("weights_column", request.weight_column)
        })
        
        return WeightsResponse(
            status="success",
            message="Weights applied successfully",
            session_id=request.session_id,
            weights_summary=weights_summary,
            weighted_statistics=weighted_stats,
            unweighted_statistics=unweighted_stats,
            margins_of_error=margins_of_error
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error applying weights: {str(e)}")

@router.post("/weights/preview")
async def preview_weights(request: WeightsRequest):
    """
    Preview weight application without modifying data
    """
    try:
        if request.session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[request.session_id]
        df = session["current_data"].copy()
        schema = session["schema"]
        
        weights_service = WeightsService()
        
        # Generate preview based on method
        if request.weight_method == "design_weights":
            if not request.weight_column:
                weight_col = weights_service.detect_weight_column(df, schema)
                if not weight_col:
                    raise HTTPException(status_code=400, detail="No weight column specified or detected")
                request.weight_column = weight_col
            
            preview = await weights_service.preview_design_weights(df, request.weight_column, schema)
            
        elif request.weight_method in ["post_stratification", "raking"]:
            if not request.target_variables:
                raise HTTPException(status_code=400, detail="Target variables required for preview")
            
            preview = await weights_service.preview_calibration_weights(
                df, request.target_variables, request.population_totals or {}, schema
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported weight method: {request.weight_method}")
        
        return {
            "status": "success",
            "session_id": request.session_id,
            "preview": preview
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating weights preview: {str(e)}")

@router.get("/weights/recommendations/{session_id}")
async def get_weight_recommendations(session_id: str):
    """
    Get recommendations for weight application
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        df = session["current_data"]
        schema = session["schema"]
        
        weights_service = WeightsService()
        recommendations = weights_service.get_weight_recommendations(df, schema)
        
        return {
            "status": "success",
            "session_id": session_id,
            "recommendations": recommendations
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating recommendations: {str(e)}")

@router.get("/weights/diagnostics/{session_id}")
async def get_weight_diagnostics(session_id: str):
    """
    Get weight diagnostics and quality assessment
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        
        if not session.get("weights_applied"):
            raise HTTPException(status_code=400, detail="No weights have been applied to this session")
        
        df = session["current_data"]
        weights_column = session.get("weights_column")
        
        weights_service = WeightsService()
        diagnostics = await weights_service.compute_weight_diagnostics(df, weights_column)
        
        return {
            "status": "success",
            "session_id": session_id,
            "diagnostics": diagnostics
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error computing diagnostics: {str(e)}")

@router.post("/weights/compare")
async def compare_weight_methods(session_id: str, methods: List[str]):
    """
    Compare different weighting methods
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        df = session["current_data"].copy()
        schema = session["schema"]
        
        weights_service = WeightsService()
        comparison = await weights_service.compare_weight_methods(df, methods, schema)
        
        return {
            "status": "success",
            "session_id": session_id,
            "comparison": comparison
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error comparing methods: {str(e)}")

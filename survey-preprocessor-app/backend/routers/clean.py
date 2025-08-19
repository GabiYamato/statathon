"""
Cleaning router for data preprocessing operations
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from datetime import datetime

from services.imputation import ImputationService
from services.outliers import OutlierService
from services.validation import ValidationService
from routers.upload import SESSION_DATA

router = APIRouter()

class CleaningRequest(BaseModel):
    session_id: str
    imputation_methods: Optional[Dict[str, str]] = None
    outlier_methods: Optional[Dict[str, str]] = None
    validation_rules: Optional[Dict[str, Any]] = None
    auto_apply: bool = True

class CleaningResponse(BaseModel):
    status: str
    message: str
    session_id: str
    cleaning_summary: Dict[str, Any]
    data_quality_report: Dict[str, Any]

@router.post("/clean", response_model=CleaningResponse)
async def clean_data(request: CleaningRequest):
    """
    Apply comprehensive data cleaning pipeline
    """
    try:
        if request.session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[request.session_id]
        df = session["current_data"].copy()
        schema = session["schema"]
        
        cleaning_summary = {
            "steps_applied": [],
            "rows_before": len(df),
            "columns_before": len(df.columns),
            "missing_values_before": df.isnull().sum().sum(),
            "outliers_detected": {},
            "validation_issues": {}
        }
        
        # Initialize services
        imputation_service = ImputationService()
        outlier_service = OutlierService()
        validation_service = ValidationService()
        
        # Step 1: Handle missing values
        if request.imputation_methods or request.auto_apply:
            methods = request.imputation_methods or schema.get("suggested_preprocessing", {}).get("imputation", {})
            
            if methods:
                df, imputation_log = await imputation_service.apply_imputation(df, methods, schema)
                cleaning_summary["steps_applied"].append("imputation")
                cleaning_summary["imputation_log"] = imputation_log
                
                session["processing_log"].append({
                    "step": "imputation",
                    "timestamp": datetime.now().isoformat(),
                    "details": f"Applied imputation to {len(methods)} columns",
                    "methods_used": methods
                })
        
        # Step 2: Outlier detection and handling
        if request.outlier_methods or request.auto_apply:
            methods = request.outlier_methods or schema.get("suggested_preprocessing", {}).get("outlier_detection", {})
            
            if methods:
                df, outlier_log = await outlier_service.detect_and_handle_outliers(df, methods, schema)
                cleaning_summary["steps_applied"].append("outlier_handling")
                cleaning_summary["outliers_detected"] = outlier_log
                
                session["processing_log"].append({
                    "step": "outlier_handling",
                    "timestamp": datetime.now().isoformat(),
                    "details": f"Processed outliers in {len(methods)} columns",
                    "methods_used": methods
                })
        
        # Step 3: Data validation
        if request.validation_rules or request.auto_apply:
            validation_results = await validation_service.validate_data(df, schema, request.validation_rules)
            cleaning_summary["steps_applied"].append("validation")
            cleaning_summary["validation_issues"] = validation_results
            
            session["processing_log"].append({
                "step": "validation",
                "timestamp": datetime.now().isoformat(),
                "details": f"Validated data with {len(validation_results.get('rules_applied', []))} rules"
            })
        
        # Update session with cleaned data
        session["current_data"] = df
        cleaning_summary.update({
            "rows_after": len(df),
            "columns_after": len(df.columns),
            "missing_values_after": df.isnull().sum().sum(),
            "data_reduction_percentage": round((1 - len(df) / cleaning_summary["rows_before"]) * 100, 2)
        })
        
        # Generate data quality report
        data_quality_report = await _generate_data_quality_report(df, schema)
        
        return CleaningResponse(
            status="success",
            message="Data cleaning completed successfully",
            session_id=request.session_id,
            cleaning_summary=cleaning_summary,
            data_quality_report=data_quality_report
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during cleaning: {str(e)}")

@router.post("/clean/preview")
async def preview_cleaning(request: CleaningRequest):
    """
    Preview cleaning operations without applying them
    """
    try:
        if request.session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[request.session_id]
        df = session["current_data"].copy()
        schema = session["schema"]
        
        preview_results = {
            "imputation_preview": {},
            "outlier_preview": {},
            "validation_preview": {}
        }
        
        # Initialize services
        imputation_service = ImputationService()
        outlier_service = OutlierService()
        validation_service = ValidationService()
        
        # Preview imputation
        if request.imputation_methods or request.auto_apply:
            methods = request.imputation_methods or schema.get("suggested_preprocessing", {}).get("imputation", {})
            if methods:
                preview_results["imputation_preview"] = await imputation_service.preview_imputation(df, methods, schema)
        
        # Preview outlier detection
        if request.outlier_methods or request.auto_apply:
            methods = request.outlier_methods or schema.get("suggested_preprocessing", {}).get("outlier_detection", {})
            if methods:
                preview_results["outlier_preview"] = await outlier_service.preview_outlier_detection(df, methods, schema)
        
        # Preview validation
        if request.validation_rules or request.auto_apply:
            preview_results["validation_preview"] = await validation_service.preview_validation(df, schema, request.validation_rules)
        
        return {
            "status": "success",
            "message": "Cleaning preview generated",
            "session_id": request.session_id,
            "preview": preview_results
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating preview: {str(e)}")

@router.get("/clean/suggestions/{session_id}")
async def get_cleaning_suggestions(session_id: str):
    """
    Get AI-powered cleaning suggestions based on data analysis
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        df = session["current_data"]
        schema = session["schema"]
        
        # Generate intelligent suggestions
        suggestions = {
            "priority_actions": [],
            "optional_improvements": [],
            "data_quality_score": 0,
            "estimated_improvement": {}
        }
        
        # Analyze data quality issues
        missing_percentage = (df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100
        duplicate_percentage = (df.duplicated().sum() / len(df)) * 100
        
        # Priority suggestions
        if missing_percentage > 10:
            suggestions["priority_actions"].append({
                "action": "handle_missing_values",
                "severity": "high",
                "description": f"Dataset contains {missing_percentage:.1f}% missing values",
                "recommended_methods": ["knn_imputation", "median_imputation"]
            })
        
        if duplicate_percentage > 5:
            suggestions["priority_actions"].append({
                "action": "remove_duplicates",
                "severity": "medium",
                "description": f"Dataset contains {duplicate_percentage:.1f}% duplicate rows",
                "recommended_methods": ["drop_duplicates"]
            })
        
        # Optional improvements
        for col_name, col_info in schema["columns"].items():
            if col_info["data_type"] == "numeric" and "outliers" not in col_info:
                suggestions["optional_improvements"].append({
                    "action": "outlier_detection",
                    "column": col_name,
                    "description": f"Consider outlier detection for numeric column '{col_name}'",
                    "recommended_methods": ["iqr", "zscore"]
                })
        
        # Calculate data quality score (0-100)
        quality_score = max(0, 100 - (missing_percentage * 2) - (duplicate_percentage * 3))
        suggestions["data_quality_score"] = round(quality_score, 1)
        
        return {
            "status": "success",
            "session_id": session_id,
            "suggestions": suggestions
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating suggestions: {str(e)}")

async def _generate_data_quality_report(df, schema):
    """Generate comprehensive data quality report"""
    report = {
        "overall_quality": "good",
        "completeness": {},
        "consistency": {},
        "validity": {},
        "recommendations": []
    }
    
    # Completeness analysis
    missing_by_column = df.isnull().sum()
    report["completeness"] = {
        "total_missing": int(missing_by_column.sum()),
        "missing_percentage": round((missing_by_column.sum() / (len(df) * len(df.columns))) * 100, 2),
        "columns_with_missing": missing_by_column[missing_by_column > 0].to_dict()
    }
    
    # Consistency analysis
    duplicate_count = df.duplicated().sum()
    report["consistency"] = {
        "duplicate_rows": int(duplicate_count),
        "duplicate_percentage": round((duplicate_count / len(df)) * 100, 2)
    }
    
    # Validity analysis (basic)
    report["validity"] = {
        "data_types_consistent": True,
        "range_violations": {},
        "format_violations": {}
    }
    
    # Generate recommendations
    if report["completeness"]["missing_percentage"] > 5:
        report["recommendations"].append("Consider imputation strategies for missing values")
    
    if report["consistency"]["duplicate_percentage"] > 1:
        report["recommendations"].append("Remove duplicate rows to improve data quality")
    
    # Determine overall quality
    if report["completeness"]["missing_percentage"] < 5 and report["consistency"]["duplicate_percentage"] < 1:
        report["overall_quality"] = "excellent"
    elif report["completeness"]["missing_percentage"] < 15 and report["consistency"]["duplicate_percentage"] < 5:
        report["overall_quality"] = "good"
    else:
        report["overall_quality"] = "needs_improvement"
    
    return report

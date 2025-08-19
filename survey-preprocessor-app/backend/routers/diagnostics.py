"""
Diagnostics router for data analysis and visualization endpoints
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional, List
import pandas as pd
import numpy as np
from datetime import datetime

from routers.upload import SESSION_DATA
from utils.reports import ReportGenerator

router = APIRouter()

@router.get("/diagnostics/{session_id}")
async def get_diagnostics(session_id: str):
    """
    Get comprehensive diagnostics for the current session
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        df = session["current_data"]
        schema = session["schema"]
        processing_log = session["processing_log"]
        
        # Generate comprehensive diagnostics
        diagnostics = {
            "session_info": {
                "session_id": session_id,
                "filename": session.get("filename", "Unknown"),
                "upload_timestamp": session.get("upload_timestamp"),
                "processing_steps": len(processing_log)
            },
            "data_overview": await _get_data_overview(df, schema),
            "quality_metrics": await _calculate_quality_metrics(df, schema),
            "column_diagnostics": await _analyze_columns_detailed(df, schema),
            "missing_values": await _analyze_missing_values(df),
            "data_types": await _analyze_data_types(df, schema),
            "statistical_summary": await _get_statistical_summary(df, schema),
            "processing_impact": await _analyze_processing_impact(df, session)
        }
        
        return {
            "status": "success",
            "session_id": session_id,
            "diagnostics": diagnostics,
            "generated_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating diagnostics: {str(e)}")

@router.get("/diagnostics/{session_id}/visualizations")
async def get_visualizations(session_id: str, chart_types: Optional[List[str]] = None):
    """
    Generate diagnostic visualizations
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        df = session["current_data"]
        schema = session["schema"]
        
        # Initialize report generator for visualizations
        report_generator = ReportGenerator()
        
        # Generate visualizations based on requested types
        if not chart_types:
            chart_types = ["missing_values", "data_types", "distributions", "correlations"]
        
        visualizations = {}
        
        for chart_type in chart_types:
            try:
                if chart_type == "missing_values":
                    visualizations["missing_values"] = report_generator._create_missing_values_chart(df)
                elif chart_type == "data_types":
                    visualizations["data_types"] = report_generator._create_data_type_chart(schema)
                elif chart_type == "distributions":
                    numeric_cols = [col for col, info in schema.get("columns", {}).items() 
                                  if info.get("data_type") == "numeric"]
                    if numeric_cols:
                        visualizations["distributions"] = report_generator._create_distribution_plots(df, numeric_cols[:6])
                elif chart_type == "correlations":
                    visualizations["correlations"] = await _create_correlation_heatmap(df, schema)
                elif chart_type == "quality_breakdown":
                    visualizations["quality_breakdown"] = report_generator._create_quality_breakdown_chart(df, schema)
                    
            except Exception as chart_error:
                visualizations[f"{chart_type}_error"] = f"Error generating {chart_type}: {str(chart_error)}"
        
        return {
            "status": "success",
            "session_id": session_id,
            "visualizations": visualizations,
            "available_chart_types": ["missing_values", "data_types", "distributions", "correlations", "quality_breakdown"]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating visualizations: {str(e)}")

@router.get("/diagnostics/{session_id}/quality-report")
async def get_quality_report(session_id: str):
    """
    Get detailed data quality report
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        df = session["current_data"]
        schema = session["schema"]
        
        quality_report = {
            "overall_score": await _calculate_overall_quality_score(df, schema),
            "dimensions": {
                "completeness": await _assess_completeness(df),
                "validity": await _assess_validity(df, schema),
                "consistency": await _assess_consistency(df),
                "uniqueness": await _assess_uniqueness(df),
                "accuracy": await _assess_accuracy(df, schema)
            },
            "issues_found": await _identify_quality_issues(df, schema),
            "recommendations": await _generate_quality_recommendations(df, schema),
            "trend_analysis": await _analyze_quality_trends(session)
        }
        
        return {
            "status": "success",
            "session_id": session_id,
            "quality_report": quality_report
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating quality report: {str(e)}")

@router.get("/diagnostics/{session_id}/column/{column_name}")
async def get_column_diagnostics(session_id: str, column_name: str):
    """
    Get detailed diagnostics for a specific column
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        df = session["current_data"]
        schema = session["schema"]
        
        if column_name not in df.columns:
            raise HTTPException(status_code=404, detail=f"Column '{column_name}' not found")
        
        column_diagnostics = await _analyze_single_column(df[column_name], column_name, schema)
        
        return {
            "status": "success",
            "session_id": session_id,
            "column_name": column_name,
            "diagnostics": column_diagnostics
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing column: {str(e)}")

@router.get("/diagnostics/{session_id}/processing-log")
async def get_processing_log(session_id: str):
    """
    Get detailed processing log with performance metrics
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = SESSION_DATA[session_id]
        processing_log = session["processing_log"]
        
        # Enhance log with additional metrics
        enhanced_log = []
        for i, log_entry in enumerate(processing_log):
            enhanced_entry = log_entry.copy()
            
            # Add sequence number
            enhanced_entry["sequence"] = i + 1
            
            # Calculate time since previous step
            if i > 0:
                try:
                    current_time = datetime.fromisoformat(log_entry["timestamp"])
                    previous_time = datetime.fromisoformat(processing_log[i-1]["timestamp"])
                    duration = (current_time - previous_time).total_seconds()
                    enhanced_entry["duration_seconds"] = round(duration, 2)
                except:
                    enhanced_entry["duration_seconds"] = None
            
            enhanced_log.append(enhanced_entry)
        
        # Calculate total processing time
        if len(processing_log) >= 2:
            try:
                start_time = datetime.fromisoformat(processing_log[0]["timestamp"])
                end_time = datetime.fromisoformat(processing_log[-1]["timestamp"])
                total_duration = (end_time - start_time).total_seconds()
            except:
                total_duration = None
        else:
            total_duration = None
        
        return {
            "status": "success",
            "session_id": session_id,
            "processing_log": enhanced_log,
            "summary": {
                "total_steps": len(processing_log),
                "total_duration_seconds": total_duration,
                "steps_by_type": _count_steps_by_type(processing_log)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving processing log: {str(e)}")

@router.post("/diagnostics/{session_id}/export")
async def export_diagnostics(session_id: str, export_format: str = "json"):
    """
    Export diagnostics data in specified format
    """
    try:
        if session_id not in SESSION_DATA:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get full diagnostics
        diagnostics_response = await get_diagnostics(session_id)
        diagnostics_data = diagnostics_response["diagnostics"]
        
        if export_format == "json":
            return {
                "status": "success",
                "export_format": "json",
                "data": diagnostics_data
            }
        elif export_format == "csv":
            # Convert to CSV-friendly format
            csv_data = await _convert_diagnostics_to_csv(diagnostics_data)
            return {
                "status": "success",
                "export_format": "csv",
                "data": csv_data
            }
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported export format: {export_format}")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error exporting diagnostics: {str(e)}")

# Helper functions

async def _get_data_overview(df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
    """Get basic data overview"""
    return {
        "shape": {"rows": len(df), "columns": len(df.columns)},
        "memory_usage": {
            "total_mb": round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2),
            "per_column": df.memory_usage(deep=True).to_dict()
        },
        "data_types": df.dtypes.value_counts().to_dict(),
        "missing_overview": {
            "total_missing": int(df.isnull().sum().sum()),
            "missing_percentage": round((df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100, 2),
            "columns_with_missing": int((df.isnull().sum() > 0).sum())
        }
    }

async def _calculate_quality_metrics(df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate comprehensive quality metrics"""
    total_cells = len(df) * len(df.columns)
    missing_cells = df.isnull().sum().sum()
    
    return {
        "completeness_score": round(100 - (missing_cells / total_cells * 100), 2),
        "uniqueness_score": round(100 - (df.duplicated().sum() / len(df) * 100), 2),
        "consistency_score": 95,  # Placeholder
        "validity_score": 90,     # Placeholder
        "overall_score": round((100 - (missing_cells / total_cells * 100) + 100 - (df.duplicated().sum() / len(df) * 100)) / 2, 2)
    }

async def _analyze_columns_detailed(df: pd.DataFrame, schema: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Detailed analysis of each column"""
    column_analysis = []
    
    for column in df.columns:
        col_info = schema.get("columns", {}).get(column, {})
        series = df[column]
        
        analysis = {
            "name": column,
            "data_type": col_info.get("data_type", "unknown"),
            "missing_count": int(series.isnull().sum()),
            "missing_percentage": round((series.isnull().sum() / len(series)) * 100, 2),
            "unique_count": int(series.nunique()),
            "unique_percentage": round((series.nunique() / len(series)) * 100, 2),
            "memory_usage_mb": round(series.memory_usage(deep=True) / 1024 / 1024, 4)
        }
        
        # Add type-specific analysis
        if col_info.get("data_type") == "numeric":
            numeric_series = pd.to_numeric(series, errors='coerce')
            if not numeric_series.empty:
                analysis.update({
                    "min_value": float(numeric_series.min()),
                    "max_value": float(numeric_series.max()),
                    "mean": float(numeric_series.mean()),
                    "median": float(numeric_series.median()),
                    "std": float(numeric_series.std()),
                    "skewness": float(numeric_series.skew()),
                    "kurtosis": float(numeric_series.kurtosis()),
                    "zeros_count": int((numeric_series == 0).sum()),
                    "negatives_count": int((numeric_series < 0).sum())
                })
        
        elif col_info.get("data_type") == "categorical":
            value_counts = series.value_counts()
            analysis.update({
                "top_values": value_counts.head(10).to_dict(),
                "least_frequent": value_counts.tail(5).to_dict(),
                "mode": value_counts.index[0] if not value_counts.empty else None,
                "entropy": -sum(p * np.log2(p) for p in value_counts / len(series) if p > 0)
            })
        
        column_analysis.append(analysis)
    
    return column_analysis

async def _analyze_missing_values(df: pd.DataFrame) -> Dict[str, Any]:
    """Analyze missing value patterns"""
    missing_by_column = df.isnull().sum()
    missing_by_row = df.isnull().sum(axis=1)
    
    # Find missing value patterns
    missing_patterns = df.isnull().apply(tuple, axis=1).value_counts()
    
    return {
        "by_column": missing_by_column[missing_by_column > 0].to_dict(),
        "by_row_stats": {
            "max_missing_per_row": int(missing_by_row.max()),
            "avg_missing_per_row": round(missing_by_row.mean(), 2),
            "rows_with_missing": int((missing_by_row > 0).sum())
        },
        "patterns": {
            "total_patterns": len(missing_patterns),
            "most_common_pattern": str(missing_patterns.index[0]) if not missing_patterns.empty else None,
            "pattern_distribution": missing_patterns.head(5).to_dict()
        }
    }

async def _analyze_data_types(df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze data type distribution"""
    detected_types = {}
    schema_types = {}
    
    for column in df.columns:
        detected_types[column] = str(df[column].dtype)
        schema_types[column] = schema.get("columns", {}).get(column, {}).get("data_type", "unknown")
    
    type_distribution = pd.Series(list(schema_types.values())).value_counts().to_dict()
    
    return {
        "distribution": type_distribution,
        "detected_vs_schema": {
            "matches": sum(1 for col in df.columns if detected_types[col] == schema_types[col]),
            "mismatches": [col for col in df.columns if detected_types[col] != schema_types[col]]
        },
        "by_column": {col: {"detected": detected_types[col], "schema": schema_types[col]} 
                      for col in df.columns}
    }

async def _get_statistical_summary(df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
    """Get statistical summary for numeric columns"""
    numeric_columns = [col for col, info in schema.get("columns", {}).items() 
                      if info.get("data_type") == "numeric"]
    
    if not numeric_columns:
        return {"message": "No numeric columns found"}
    
    numeric_df = df[numeric_columns].select_dtypes(include=[np.number])
    
    if numeric_df.empty:
        return {"message": "No valid numeric data found"}
    
    summary = numeric_df.describe().to_dict()
    
    # Add additional statistics
    for col in numeric_df.columns:
        if col in summary:
            series = numeric_df[col].dropna()
            if not series.empty:
                summary[col]["variance"] = float(series.var())
                summary[col]["skewness"] = float(series.skew())
                summary[col]["kurtosis"] = float(series.kurtosis())
    
    return summary

async def _analyze_processing_impact(df: pd.DataFrame, session: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze the impact of processing steps"""
    original_df = session.get("original_data")
    if original_df is None:
        return {"message": "Original data not available for comparison"}
    
    return {
        "row_changes": {
            "original_rows": len(original_df),
            "current_rows": len(df),
            "rows_removed": len(original_df) - len(df),
            "removal_percentage": round(((len(original_df) - len(df)) / len(original_df)) * 100, 2)
        },
        "column_changes": {
            "original_columns": len(original_df.columns),
            "current_columns": len(df.columns),
            "columns_removed": len(original_df.columns) - len(df.columns)
        },
        "missing_values_impact": {
            "original_missing": int(original_df.isnull().sum().sum()),
            "current_missing": int(df.isnull().sum().sum()),
            "missing_reduction": int(original_df.isnull().sum().sum() - df.isnull().sum().sum())
        }
    }

async def _create_correlation_heatmap(df: pd.DataFrame, schema: Dict[str, Any]) -> str:
    """Create correlation heatmap for numeric columns"""
    import matplotlib.pyplot as plt
    import seaborn as sns
    from io import BytesIO
    import base64
    
    numeric_columns = [col for col, info in schema.get("columns", {}).items() 
                      if info.get("data_type") == "numeric"]
    
    if len(numeric_columns) < 2:
        # Create a placeholder image
        plt.figure(figsize=(6, 4))
        plt.text(0.5, 0.5, 'Insufficient numeric columns\nfor correlation analysis', 
                ha='center', va='center', fontsize=12)
        plt.xlim(0, 1)
        plt.ylim(0, 1)
        plt.axis('off')
    else:
        numeric_df = df[numeric_columns].select_dtypes(include=[np.number])
        correlation_matrix = numeric_df.corr()
        
        plt.figure(figsize=(10, 8))
        sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', center=0, 
                   square=True, fmt='.2f')
        plt.title('Correlation Matrix', fontsize=14, fontweight='bold')
        plt.tight_layout()
    
    # Convert to base64
    buffer = BytesIO()
    plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.read()).decode('utf-8')
    plt.close()
    
    return f"data:image/png;base64,{image_base64}"

async def _calculate_overall_quality_score(df: pd.DataFrame, schema: Dict[str, Any]) -> float:
    """Calculate overall quality score"""
    metrics = await _calculate_quality_metrics(df, schema)
    return metrics["overall_score"]

async def _assess_completeness(df: pd.DataFrame) -> Dict[str, Any]:
    """Assess data completeness"""
    total_cells = len(df) * len(df.columns)
    missing_cells = df.isnull().sum().sum()
    
    return {
        "score": round(100 - (missing_cells / total_cells * 100), 2),
        "missing_cells": int(missing_cells),
        "total_cells": int(total_cells),
        "complete_rows": int(len(df) - df.isnull().any(axis=1).sum())
    }

async def _assess_validity(df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
    """Assess data validity"""
    # Placeholder implementation
    return {
        "score": 90,
        "valid_formats": 95,
        "valid_ranges": 85,
        "valid_types": 90
    }

async def _assess_consistency(df: pd.DataFrame) -> Dict[str, Any]:
    """Assess data consistency"""
    duplicate_count = df.duplicated().sum()
    
    return {
        "score": round(100 - (duplicate_count / len(df) * 100), 2),
        "duplicate_rows": int(duplicate_count),
        "unique_rows": int(len(df) - duplicate_count)
    }

async def _assess_uniqueness(df: pd.DataFrame) -> Dict[str, Any]:
    """Assess data uniqueness"""
    return await _assess_consistency(df)  # Same as consistency for now

async def _assess_accuracy(df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
    """Assess data accuracy"""
    # Placeholder implementation
    return {
        "score": 85,
        "estimated_errors": 15
    }

async def _identify_quality_issues(df: pd.DataFrame, schema: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Identify specific quality issues"""
    issues = []
    
    # Missing values
    missing_by_column = df.isnull().sum()
    for col, missing_count in missing_by_column.items():
        if missing_count > 0:
            issues.append({
                "type": "missing_values",
                "column": col,
                "count": int(missing_count),
                "percentage": round((missing_count / len(df)) * 100, 2),
                "severity": "high" if missing_count / len(df) > 0.2 else "medium"
            })
    
    # Duplicates
    duplicate_count = df.duplicated().sum()
    if duplicate_count > 0:
        issues.append({
            "type": "duplicate_rows",
            "count": int(duplicate_count),
            "percentage": round((duplicate_count / len(df)) * 100, 2),
            "severity": "medium" if duplicate_count / len(df) > 0.05 else "low"
        })
    
    return issues

async def _generate_quality_recommendations(df: pd.DataFrame, schema: Dict[str, Any]) -> List[str]:
    """Generate quality improvement recommendations"""
    recommendations = []
    
    # Missing values recommendations
    missing_percentage = (df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100
    if missing_percentage > 10:
        recommendations.append(f"Address {missing_percentage:.1f}% missing values using appropriate imputation methods")
    
    # Duplicate recommendations
    duplicate_percentage = (df.duplicated().sum() / len(df)) * 100
    if duplicate_percentage > 5:
        recommendations.append(f"Remove {duplicate_percentage:.1f}% duplicate rows to improve data quality")
    
    # Data type recommendations
    for col, info in schema.get("columns", {}).items():
        if info.get("data_type") == "categorical" and info.get("unique_count", 0) > 100:
            recommendations.append(f"Consider encoding or grouping high-cardinality column '{col}'")
    
    if not recommendations:
        recommendations.append("Data quality appears good - no immediate issues identified")
    
    return recommendations

async def _analyze_quality_trends(session: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze quality trends over processing steps"""
    # Placeholder implementation
    return {
        "trend": "improving",
        "quality_change": "+15%",
        "steps_impact": "positive"
    }

async def _analyze_single_column(series: pd.Series, column_name: str, schema: Dict[str, Any]) -> Dict[str, Any]:
    """Detailed analysis of a single column"""
    col_info = schema.get("columns", {}).get(column_name, {})
    
    analysis = {
        "basic_stats": {
            "count": len(series),
            "missing": int(series.isnull().sum()),
            "missing_percentage": round((series.isnull().sum() / len(series)) * 100, 2),
            "unique_count": int(series.nunique()),
            "data_type": col_info.get("data_type", "unknown")
        }
    }
    
    # Type-specific analysis
    if col_info.get("data_type") == "numeric":
        numeric_series = pd.to_numeric(series, errors='coerce')
        if not numeric_series.empty:
            analysis["numeric_stats"] = {
                "min": float(numeric_series.min()),
                "max": float(numeric_series.max()),
                "mean": float(numeric_series.mean()),
                "median": float(numeric_series.median()),
                "std": float(numeric_series.std()),
                "variance": float(numeric_series.var()),
                "skewness": float(numeric_series.skew()),
                "kurtosis": float(numeric_series.kurtosis())
            }
            
            # Outlier detection
            Q1 = numeric_series.quantile(0.25)
            Q3 = numeric_series.quantile(0.75)
            IQR = Q3 - Q1
            outliers = numeric_series[(numeric_series < Q1 - 1.5*IQR) | (numeric_series > Q3 + 1.5*IQR)]
            
            analysis["outliers"] = {
                "count": len(outliers),
                "percentage": round((len(outliers) / len(numeric_series)) * 100, 2),
                "values": outliers.tolist()[:10]  # First 10 outliers
            }
    
    elif col_info.get("data_type") == "categorical":
        value_counts = series.value_counts()
        analysis["categorical_stats"] = {
            "top_values": value_counts.head(10).to_dict(),
            "mode": value_counts.index[0] if not value_counts.empty else None,
            "entropy": -sum(p * np.log2(p) for p in value_counts / len(series) if p > 0),
            "cardinality": len(value_counts)
        }
    
    return analysis

def _count_steps_by_type(processing_log: List[Dict]) -> Dict[str, int]:
    """Count processing steps by type"""
    step_counts = {}
    for log_entry in processing_log:
        step_type = log_entry.get("step", "unknown")
        step_counts[step_type] = step_counts.get(step_type, 0) + 1
    return step_counts

async def _convert_diagnostics_to_csv(diagnostics_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Convert diagnostics data to CSV-friendly format"""
    csv_rows = []
    
    # Convert column diagnostics to CSV rows
    for col_diag in diagnostics_data.get("column_diagnostics", []):
        csv_rows.append({
            "metric_type": "column_analysis",
            "column_name": col_diag.get("name"),
            "data_type": col_diag.get("data_type"),
            "missing_count": col_diag.get("missing_count"),
            "missing_percentage": col_diag.get("missing_percentage"),
            "unique_count": col_diag.get("unique_count")
        })
    
    return csv_rows

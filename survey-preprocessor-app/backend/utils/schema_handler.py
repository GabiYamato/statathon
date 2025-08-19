"""
Schema handling utilities for automatic detection and user-defined schemas
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
import re

class SchemaHandler:
    """Handle schema detection, validation, and merging"""
    
    def __init__(self):
        self.data_types = {
            'numeric': ['int64', 'float64', 'int32', 'float32'],
            'categorical': ['object', 'category'],
            'datetime': ['datetime64[ns]', 'datetime64'],
            'boolean': ['bool']
        }
    
    def detect_schema(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Auto-detect schema from DataFrame
        
        Args:
            df: pandas DataFrame
            
        Returns:
            dict: Detected schema with column types and properties
        """
        schema = {
            "columns": {},
            "metadata": {
                "total_rows": len(df),
                "total_columns": len(df.columns),
                "detection_confidence": "auto"
            },
            "suggested_preprocessing": {
                "imputation": {},
                "outlier_detection": {},
                "categorical_encoding": {}
            }
        }
        
        for column in df.columns:
            col_info = self._analyze_column(df[column])
            schema["columns"][column] = col_info
            
            # Add preprocessing suggestions
            if col_info["has_missing"]:
                schema["suggested_preprocessing"]["imputation"][column] = self._suggest_imputation_method(df[column], col_info)
            
            if col_info["data_type"] in ["numeric"]:
                schema["suggested_preprocessing"]["outlier_detection"][column] = "iqr"
            
            if col_info["data_type"] == "categorical" and col_info["unique_count"] > 10:
                schema["suggested_preprocessing"]["categorical_encoding"][column] = "target_encoding"
        
        return schema
    
    def _analyze_column(self, series: pd.Series) -> Dict[str, Any]:
        """Analyze individual column to determine properties"""
        col_info = {
            "name": series.name,
            "data_type": self._detect_data_type(series),
            "missing_count": series.isnull().sum(),
            "missing_percentage": round(series.isnull().sum() / len(series) * 100, 2),
            "has_missing": series.isnull().any(),
            "unique_count": series.nunique(),
            "unique_percentage": round(series.nunique() / len(series) * 100, 2)
        }
        
        # Add type-specific information
        if col_info["data_type"] == "numeric":
            col_info.update(self._analyze_numeric_column(series))
        elif col_info["data_type"] == "categorical":
            col_info.update(self._analyze_categorical_column(series))
        elif col_info["data_type"] == "datetime":
            col_info.update(self._analyze_datetime_column(series))
        
        # Detect potential roles
        col_info["potential_roles"] = self._detect_column_roles(series, col_info)
        
        return col_info
    
    def _detect_data_type(self, series: pd.Series) -> str:
        """Detect the primary data type of a column"""
        # Check for datetime
        if pd.api.types.is_datetime64_any_dtype(series):
            return "datetime"
        
        # Check for boolean
        if pd.api.types.is_bool_dtype(series):
            return "boolean"
        
        # Check for numeric
        if pd.api.types.is_numeric_dtype(series):
            return "numeric"
        
        # Try to convert to numeric
        try:
            pd.to_numeric(series.dropna(), errors='raise')
            return "numeric"
        except (ValueError, TypeError):
            pass
        
        # Try to convert to datetime
        try:
            pd.to_datetime(series.dropna(), errors='raise', infer_datetime_format=True)
            return "datetime"
        except (ValueError, TypeError):
            pass
        
        # Default to categorical
        return "categorical"
    
    def _analyze_numeric_column(self, series: pd.Series) -> Dict[str, Any]:
        """Analyze numeric column properties"""
        numeric_series = pd.to_numeric(series, errors='coerce')
        
        return {
            "min_value": float(numeric_series.min()) if not numeric_series.empty else None,
            "max_value": float(numeric_series.max()) if not numeric_series.empty else None,
            "mean": float(numeric_series.mean()) if not numeric_series.empty else None,
            "median": float(numeric_series.median()) if not numeric_series.empty else None,
            "std": float(numeric_series.std()) if not numeric_series.empty else None,
            "has_negative": (numeric_series < 0).any() if not numeric_series.empty else False,
            "has_zero": (numeric_series == 0).any() if not numeric_series.empty else False,
            "is_integer": numeric_series.dropna().apply(lambda x: float(x).is_integer()).all() if not numeric_series.empty else False
        }
    
    def _analyze_categorical_column(self, series: pd.Series) -> Dict[str, Any]:
        """Analyze categorical column properties"""
        value_counts = series.value_counts()
        
        return {
            "top_values": value_counts.head(10).to_dict(),
            "most_frequent": value_counts.index[0] if not value_counts.empty else None,
            "least_frequent": value_counts.index[-1] if not value_counts.empty else None,
            "max_length": series.astype(str).str.len().max() if not series.empty else 0,
            "min_length": series.astype(str).str.len().min() if not series.empty else 0
        }
    
    def _analyze_datetime_column(self, series: pd.Series) -> Dict[str, Any]:
        """Analyze datetime column properties"""
        try:
            dt_series = pd.to_datetime(series, errors='coerce')
            return {
                "min_date": dt_series.min().isoformat() if not dt_series.isna().all() else None,
                "max_date": dt_series.max().isoformat() if not dt_series.isna().all() else None,
                "date_range_days": (dt_series.max() - dt_series.min()).days if not dt_series.isna().all() else 0
            }
        except:
            return {}
    
    def _detect_column_roles(self, series: pd.Series, col_info: Dict[str, Any]) -> List[str]:
        """Detect potential roles for the column (ID, weight, target, etc.)"""
        roles = []
        col_name = series.name.lower()
        
        # ID column detection
        if any(keyword in col_name for keyword in ['id', 'key', 'identifier']):
            roles.append("identifier")
        elif col_info["unique_percentage"] > 95:
            roles.append("potential_identifier")
        
        # Weight column detection
        if any(keyword in col_name for keyword in ['weight', 'wt', 'sampling']):
            roles.append("weight")
        
        # Target variable detection
        if any(keyword in col_name for keyword in ['target', 'outcome', 'response', 'dependent']):
            roles.append("target")
        
        # Date/time column
        if col_info["data_type"] == "datetime":
            roles.append("temporal")
        
        # High cardinality categorical (might need special handling)
        if col_info["data_type"] == "categorical" and col_info["unique_count"] > 50:
            roles.append("high_cardinality")
        
        return roles
    
    def _suggest_imputation_method(self, series: pd.Series, col_info: Dict[str, Any]) -> str:
        """Suggest the best imputation method for a column"""
        missing_percentage = col_info["missing_percentage"]
        
        if missing_percentage > 50:
            return "drop_column"
        elif missing_percentage > 30:
            return "knn"
        elif col_info["data_type"] == "numeric":
            # Check distribution for best strategy
            if col_info.get("std", 0) > col_info.get("mean", 0) * 0.5:
                return "median"  # Skewed distribution
            else:
                return "mean"   # Normal distribution
        elif col_info["data_type"] == "categorical":
            return "mode"
        else:
            return "forward_fill"
    
    def merge_schemas(self, detected_schema: Dict[str, Any], user_schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge user-provided schema with auto-detected schema
        
        Args:
            detected_schema: Auto-detected schema
            user_schema: User-provided schema overrides
            
        Returns:
            dict: Merged schema
        """
        merged_schema = detected_schema.copy()
        
        # Update metadata
        if "metadata" in user_schema:
            merged_schema["metadata"].update(user_schema["metadata"])
            merged_schema["metadata"]["detection_confidence"] = "user_assisted"
        
        # Update column definitions
        if "columns" in user_schema:
            for col_name, col_def in user_schema["columns"].items():
                if col_name in merged_schema["columns"]:
                    merged_schema["columns"][col_name].update(col_def)
                else:
                    merged_schema["columns"][col_name] = col_def
        
        # Update preprocessing suggestions
        if "suggested_preprocessing" in user_schema:
            for preprocess_type, methods in user_schema["suggested_preprocessing"].items():
                if preprocess_type in merged_schema["suggested_preprocessing"]:
                    merged_schema["suggested_preprocessing"][preprocess_type].update(methods)
                else:
                    merged_schema["suggested_preprocessing"][preprocess_type] = methods
        
        return merged_schema
    
    def validate_schema(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that DataFrame matches the provided schema
        
        Args:
            df: pandas DataFrame
            schema: Schema definition
            
        Returns:
            dict: Validation results
        """
        validation_results = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "column_validations": {}
        }
        
        # Check if all schema columns exist in DataFrame
        schema_columns = set(schema.get("columns", {}).keys())
        df_columns = set(df.columns)
        
        missing_columns = schema_columns - df_columns
        extra_columns = df_columns - schema_columns
        
        if missing_columns:
            validation_results["errors"].append(f"Missing columns: {list(missing_columns)}")
            validation_results["is_valid"] = False
        
        if extra_columns:
            validation_results["warnings"].append(f"Extra columns not in schema: {list(extra_columns)}")
        
        # Validate each column
        for col_name, col_schema in schema.get("columns", {}).items():
            if col_name in df.columns:
                col_validation = self._validate_column(df[col_name], col_schema)
                validation_results["column_validations"][col_name] = col_validation
                
                if not col_validation["is_valid"]:
                    validation_results["is_valid"] = False
                    validation_results["errors"].extend(col_validation["errors"])
        
        return validation_results
    
    def _validate_column(self, series: pd.Series, col_schema: Dict[str, Any]) -> Dict[str, Any]:
        """Validate individual column against schema"""
        validation = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        expected_type = col_schema.get("data_type")
        actual_type = self._detect_data_type(series)
        
        if expected_type and expected_type != actual_type:
            validation["errors"].append(f"Type mismatch: expected {expected_type}, got {actual_type}")
            validation["is_valid"] = False
        
        return validation

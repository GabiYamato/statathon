"""
Imputation service for handling missing values
"""

import pandas as pd
import numpy as np
from sklearn.impute import KNNImputer, SimpleImputer
from sklearn.preprocessing import LabelEncoder
from typing import Dict, Tuple, Any
import warnings
warnings.filterwarnings('ignore')

class ImputationService:
    """Service for handling missing value imputation"""
    
    def __init__(self):
        self.supported_methods = {
            'mean': self._mean_imputation,
            'median': self._median_imputation,
            'mode': self._mode_imputation,
            'knn': self._knn_imputation,
            'forward_fill': self._forward_fill,
            'backward_fill': self._backward_fill,
            'drop_column': self._drop_column,
            'constant': self._constant_imputation
        }
    
    async def apply_imputation(self, df: pd.DataFrame, methods: Dict[str, str], schema: Dict[str, Any]) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Apply imputation methods to specified columns
        
        Args:
            df: DataFrame to process
            methods: Dictionary mapping column names to imputation methods
            schema: Schema information for the dataset
            
        Returns:
            Tuple of (processed DataFrame, imputation log)
        """
        df_imputed = df.copy()
        imputation_log = {
            "methods_applied": {},
            "values_imputed": {},
            "warnings": [],
            "errors": []
        }
        
        for column, method in methods.items():
            if column not in df.columns:
                imputation_log["errors"].append(f"Column '{column}' not found in dataset")
                continue
            
            try:
                # Check if column has missing values
                missing_count = df[column].isnull().sum()
                if missing_count == 0:
                    imputation_log["warnings"].append(f"Column '{column}' has no missing values")
                    continue
                
                # Apply imputation method
                if method in self.supported_methods:
                    df_imputed[column] = await self.supported_methods[method](df_imputed[column], schema.get("columns", {}).get(column, {}))
                    
                    imputation_log["methods_applied"][column] = method
                    imputation_log["values_imputed"][column] = missing_count
                else:
                    imputation_log["errors"].append(f"Unsupported imputation method '{method}' for column '{column}'")
                    
            except Exception as e:
                imputation_log["errors"].append(f"Error imputing column '{column}': {str(e)}")
        
        return df_imputed, imputation_log
    
    async def preview_imputation(self, df: pd.DataFrame, methods: Dict[str, str], schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Preview imputation effects without applying them
        
        Returns:
            Dictionary with preview information for each column
        """
        preview = {}
        
        for column, method in methods.items():
            if column not in df.columns:
                continue
                
            missing_count = df[column].isnull().sum()
            if missing_count == 0:
                continue
            
            col_info = schema.get("columns", {}).get(column, {})
            
            preview[column] = {
                "method": method,
                "missing_count": missing_count,
                "missing_percentage": round((missing_count / len(df)) * 100, 2),
                "data_type": col_info.get("data_type", "unknown"),
                "estimated_values": await self._preview_method(df[column], method, col_info)
            }
        
        return preview
    
    async def _preview_method(self, series: pd.Series, method: str, col_info: Dict[str, Any]) -> Dict[str, Any]:
        """Preview what values would be imputed"""
        preview_info = {"strategy": method}
        
        if method == "mean" and col_info.get("data_type") == "numeric":
            preview_info["impute_value"] = float(series.mean())
        elif method == "median" and col_info.get("data_type") == "numeric":
            preview_info["impute_value"] = float(series.median())
        elif method == "mode":
            mode_val = series.mode()
            preview_info["impute_value"] = mode_val.iloc[0] if not mode_val.empty else "No mode found"
        elif method == "knn":
            preview_info["strategy_details"] = "K-Nearest Neighbors (k=5)"
        elif method in ["forward_fill", "backward_fill"]:
            preview_info["strategy_details"] = f"Propagate {method.split('_')[0]} valid observation"
        
        return preview_info
    
    async def _mean_imputation(self, series: pd.Series, col_info: Dict[str, Any]) -> pd.Series:
        """Impute with mean value"""
        if col_info.get("data_type") != "numeric":
            raise ValueError("Mean imputation only applicable to numeric columns")
        
        numeric_series = pd.to_numeric(series, errors='coerce')
        return numeric_series.fillna(numeric_series.mean())
    
    async def _median_imputation(self, series: pd.Series, col_info: Dict[str, Any]) -> pd.Series:
        """Impute with median value"""
        if col_info.get("data_type") != "numeric":
            raise ValueError("Median imputation only applicable to numeric columns")
        
        numeric_series = pd.to_numeric(series, errors='coerce')
        return numeric_series.fillna(numeric_series.median())
    
    async def _mode_imputation(self, series: pd.Series, col_info: Dict[str, Any]) -> pd.Series:
        """Impute with mode (most frequent value)"""
        mode_val = series.mode()
        if not mode_val.empty:
            return series.fillna(mode_val.iloc[0])
        else:
            # If no mode, use forward fill as fallback
            return series.fillna(method='ffill').fillna(method='bfill')
    
    async def _knn_imputation(self, series: pd.Series, col_info: Dict[str, Any]) -> pd.Series:
        """Impute using K-Nearest Neighbors"""
        # Note: This is a simplified version. In practice, you'd want to use
        # multiple columns for better KNN imputation
        
        if col_info.get("data_type") == "numeric":
            # For numeric data
            values = series.values.reshape(-1, 1)
            imputer = KNNImputer(n_neighbors=5)
            imputed_values = imputer.fit_transform(values)
            return pd.Series(imputed_values.flatten(), index=series.index)
        else:
            # For categorical data, fall back to mode
            return await self._mode_imputation(series, col_info)
    
    async def _forward_fill(self, series: pd.Series, col_info: Dict[str, Any]) -> pd.Series:
        """Forward fill missing values"""
        return series.fillna(method='ffill')
    
    async def _backward_fill(self, series: pd.Series, col_info: Dict[str, Any]) -> pd.Series:
        """Backward fill missing values"""
        return series.fillna(method='bfill')
    
    async def _drop_column(self, series: pd.Series, col_info: Dict[str, Any]) -> pd.Series:
        """Mark column for dropping (return None to indicate removal)"""
        # This method is handled at the DataFrame level
        return series
    
    async def _constant_imputation(self, series: pd.Series, col_info: Dict[str, Any], constant_value: Any = 0) -> pd.Series:
        """Impute with a constant value"""
        return series.fillna(constant_value)
    
    def get_imputation_recommendations(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, str]:
        """
        Get AI-powered recommendations for imputation methods
        
        Args:
            df: DataFrame to analyze
            schema: Schema information
            
        Returns:
            Dictionary mapping column names to recommended methods
        """
        recommendations = {}
        
        for column in df.columns:
            if df[column].isnull().sum() == 0:
                continue
                
            col_info = schema.get("columns", {}).get(column, {})
            missing_percentage = (df[column].isnull().sum() / len(df)) * 100
            
            # Decision logic for recommendations
            if missing_percentage > 50:
                recommendations[column] = "drop_column"
            elif col_info.get("data_type") == "numeric":
                # Check distribution for numeric columns
                if "std" in col_info and "mean" in col_info:
                    cv = col_info["std"] / abs(col_info["mean"]) if col_info["mean"] != 0 else float('inf')
                    if cv > 1:  # High variability, use median
                        recommendations[column] = "median"
                    else:
                        recommendations[column] = "mean"
                else:
                    recommendations[column] = "median"  # Default for numeric
            elif col_info.get("data_type") == "categorical":
                unique_ratio = col_info.get("unique_percentage", 0) / 100
                if unique_ratio > 0.8:  # High cardinality
                    recommendations[column] = "knn"
                else:
                    recommendations[column] = "mode"
            else:
                # Default strategy
                recommendations[column] = "forward_fill"
        
        return recommendations

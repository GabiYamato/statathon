"""
Outlier detection and handling service
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple, Any, List
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

class OutlierService:
    """Service for outlier detection and handling"""
    
    def __init__(self):
        self.supported_methods = {
            'iqr': self._iqr_detection,
            'zscore': self._zscore_detection,
            'modified_zscore': self._modified_zscore_detection,
            'isolation_forest': self._isolation_forest_detection,
            'percentile': self._percentile_detection
        }
        
        self.handling_methods = {
            'remove': self._remove_outliers,
            'cap': self._cap_outliers,
            'winsorize': self._winsorize_outliers,
            'transform': self._transform_outliers
        }
    
    async def detect_and_handle_outliers(self, df: pd.DataFrame, methods: Dict[str, str], schema: Dict[str, Any]) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Detect and handle outliers in specified columns
        
        Args:
            df: DataFrame to process
            methods: Dictionary mapping column names to detection methods
            schema: Schema information for the dataset
            
        Returns:
            Tuple of (processed DataFrame, outlier log)
        """
        df_processed = df.copy()
        outlier_log = {
            "methods_applied": {},
            "outliers_detected": {},
            "outliers_handled": {},
            "warnings": [],
            "errors": []
        }
        
        for column, method_config in methods.items():
            if column not in df.columns:
                outlier_log["errors"].append(f"Column '{column}' not found in dataset")
                continue
            
            try:
                col_info = schema.get("columns", {}).get(column, {})
                
                # Skip non-numeric columns for most outlier detection methods
                if col_info.get("data_type") != "numeric" and method_config not in ['isolation_forest']:
                    outlier_log["warnings"].append(f"Skipping non-numeric column '{column}' for method '{method_config}'")
                    continue
                
                # Parse method configuration
                if isinstance(method_config, str):
                    detection_method = method_config
                    handling_method = "cap"  # Default handling
                else:
                    detection_method = method_config.get("detection", "iqr")
                    handling_method = method_config.get("handling", "cap")
                
                # Detect outliers
                if detection_method in self.supported_methods:
                    outlier_indices = await self.supported_methods[detection_method](df_processed[column], col_info)
                    
                    outlier_log["methods_applied"][column] = {
                        "detection": detection_method,
                        "handling": handling_method
                    }
                    outlier_log["outliers_detected"][column] = len(outlier_indices)
                    
                    # Handle outliers if any found
                    if len(outlier_indices) > 0 and handling_method in self.handling_methods:
                        df_processed[column] = await self.handling_methods[handling_method](
                            df_processed[column], outlier_indices, col_info
                        )
                        outlier_log["outliers_handled"][column] = len(outlier_indices)
                    
                else:
                    outlier_log["errors"].append(f"Unsupported detection method '{detection_method}' for column '{column}'")
                    
            except Exception as e:
                outlier_log["errors"].append(f"Error processing outliers in column '{column}': {str(e)}")
        
        return df_processed, outlier_log
    
    async def preview_outlier_detection(self, df: pd.DataFrame, methods: Dict[str, str], schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Preview outlier detection without applying changes
        
        Returns:
            Dictionary with preview information for each column
        """
        preview = {}
        
        for column, method_config in methods.items():
            if column not in df.columns:
                continue
            
            try:
                col_info = schema.get("columns", {}).get(column, {})
                
                # Parse method configuration
                if isinstance(method_config, str):
                    detection_method = method_config
                    handling_method = "cap"
                else:
                    detection_method = method_config.get("detection", "iqr")
                    handling_method = method_config.get("handling", "cap")
                
                if detection_method in self.supported_methods:
                    outlier_indices = await self.supported_methods[detection_method](df[column], col_info)
                    
                    preview[column] = {
                        "detection_method": detection_method,
                        "handling_method": handling_method,
                        "outliers_count": len(outlier_indices),
                        "outliers_percentage": round((len(outlier_indices) / len(df)) * 100, 2),
                        "outlier_values": df.loc[outlier_indices, column].tolist()[:10] if len(outlier_indices) > 0 else [],
                        "data_type": col_info.get("data_type", "unknown")
                    }
                    
                    # Add method-specific information
                    if detection_method == "iqr":
                        q1 = df[column].quantile(0.25)
                        q3 = df[column].quantile(0.75)
                        iqr = q3 - q1
                        preview[column]["thresholds"] = {
                            "lower": q1 - 1.5 * iqr,
                            "upper": q3 + 1.5 * iqr
                        }
                    elif detection_method == "zscore":
                        preview[column]["thresholds"] = {
                            "zscore_limit": 3
                        }
                
            except Exception as e:
                preview[column] = {"error": f"Error analyzing column: {str(e)}"}
        
        return preview
    
    async def _iqr_detection(self, series: pd.Series, col_info: Dict[str, Any]) -> List[int]:
        """Detect outliers using Interquartile Range method"""
        numeric_series = pd.to_numeric(series, errors='coerce')
        
        Q1 = numeric_series.quantile(0.25)
        Q3 = numeric_series.quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        outlier_mask = (numeric_series < lower_bound) | (numeric_series > upper_bound)
        return numeric_series[outlier_mask].index.tolist()
    
    async def _zscore_detection(self, series: pd.Series, col_info: Dict[str, Any], threshold: float = 3) -> List[int]:
        """Detect outliers using Z-score method"""
        numeric_series = pd.to_numeric(series, errors='coerce')
        
        z_scores = np.abs(stats.zscore(numeric_series.dropna()))
        outlier_indices = numeric_series.dropna().index[z_scores > threshold]
        
        return outlier_indices.tolist()
    
    async def _modified_zscore_detection(self, series: pd.Series, col_info: Dict[str, Any], threshold: float = 3.5) -> List[int]:
        """Detect outliers using Modified Z-score method (more robust)"""
        numeric_series = pd.to_numeric(series, errors='coerce')
        
        median = numeric_series.median()
        mad = np.median(np.abs(numeric_series - median))
        
        if mad == 0:
            return []
        
        modified_z_scores = 0.6745 * (numeric_series - median) / mad
        outlier_mask = np.abs(modified_z_scores) > threshold
        
        return numeric_series[outlier_mask].index.tolist()
    
    async def _isolation_forest_detection(self, series: pd.Series, col_info: Dict[str, Any], contamination: float = 0.1) -> List[int]:
        """Detect outliers using Isolation Forest"""
        numeric_series = pd.to_numeric(series, errors='coerce')
        clean_data = numeric_series.dropna()
        
        if len(clean_data) < 10:  # Need minimum data points
            return []
        
        # Reshape for sklearn
        X = clean_data.values.reshape(-1, 1)
        
        # Apply Isolation Forest
        iso_forest = IsolationForest(contamination=contamination, random_state=42)
        outlier_labels = iso_forest.fit_predict(X)
        
        # Get indices of outliers (-1 labels)
        outlier_indices = clean_data.index[outlier_labels == -1]
        
        return outlier_indices.tolist()
    
    async def _percentile_detection(self, series: pd.Series, col_info: Dict[str, Any], lower_percentile: float = 1, upper_percentile: float = 99) -> List[int]:
        """Detect outliers using percentile method"""
        numeric_series = pd.to_numeric(series, errors='coerce')
        
        lower_bound = numeric_series.quantile(lower_percentile / 100)
        upper_bound = numeric_series.quantile(upper_percentile / 100)
        
        outlier_mask = (numeric_series < lower_bound) | (numeric_series > upper_bound)
        
        return numeric_series[outlier_mask].index.tolist()
    
    async def _remove_outliers(self, series: pd.Series, outlier_indices: List[int], col_info: Dict[str, Any]) -> pd.Series:
        """Remove outliers by setting them to NaN"""
        series_copy = series.copy()
        series_copy.loc[outlier_indices] = np.nan
        return series_copy
    
    async def _cap_outliers(self, series: pd.Series, outlier_indices: List[int], col_info: Dict[str, Any]) -> pd.Series:
        """Cap outliers to acceptable range using IQR method"""
        numeric_series = pd.to_numeric(series, errors='coerce')
        
        Q1 = numeric_series.quantile(0.25)
        Q3 = numeric_series.quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        # Cap values
        series_copy = series.copy()
        series_copy = series_copy.clip(lower=lower_bound, upper=upper_bound)
        
        return series_copy
    
    async def _winsorize_outliers(self, series: pd.Series, outlier_indices: List[int], col_info: Dict[str, Any], limits: Tuple[float, float] = (0.05, 0.05)) -> pd.Series:
        """Winsorize outliers to specified percentiles"""
        from scipy.stats import mstats
        
        numeric_series = pd.to_numeric(series, errors='coerce')
        winsorized = mstats.winsorize(numeric_series, limits=limits)
        
        return pd.Series(winsorized, index=series.index)
    
    async def _transform_outliers(self, series: pd.Series, outlier_indices: List[int], col_info: Dict[str, Any]) -> pd.Series:
        """Apply log transformation to reduce outlier impact"""
        numeric_series = pd.to_numeric(series, errors='coerce')
        
        # Add small constant if there are zero or negative values
        if (numeric_series <= 0).any():
            min_val = numeric_series.min()
            shift = abs(min_val) + 1 if min_val <= 0 else 0
            numeric_series = numeric_series + shift
        
        # Apply log transformation
        transformed = np.log1p(numeric_series)
        
        return transformed
    
    def get_outlier_recommendations(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
        """
        Get AI-powered recommendations for outlier detection and handling
        
        Args:
            df: DataFrame to analyze
            schema: Schema information
            
        Returns:
            Dictionary mapping column names to recommended methods
        """
        recommendations = {}
        
        for column in df.columns:
            col_info = schema.get("columns", {}).get(column, {})
            
            if col_info.get("data_type") != "numeric":
                continue
            
            # Analyze distribution characteristics
            numeric_series = pd.to_numeric(df[column], errors='coerce')
            
            if numeric_series.isnull().all():
                continue
            
            # Calculate distribution metrics
            skewness = numeric_series.skew()
            kurtosis = numeric_series.kurtosis()
            cv = numeric_series.std() / abs(numeric_series.mean()) if numeric_series.mean() != 0 else float('inf')
            
            # Decision logic for recommendations
            if abs(skewness) > 2:  # Highly skewed distribution
                recommendations[column] = {
                    "detection": "modified_zscore",
                    "handling": "winsorize"
                }
            elif kurtosis > 3:  # Heavy-tailed distribution
                recommendations[column] = {
                    "detection": "iqr",
                    "handling": "cap"
                }
            elif cv > 1:  # High variability
                recommendations[column] = {
                    "detection": "isolation_forest",
                    "handling": "cap"
                }
            else:  # Normal-like distribution
                recommendations[column] = {
                    "detection": "zscore",
                    "handling": "cap"
                }
        
        return recommendations

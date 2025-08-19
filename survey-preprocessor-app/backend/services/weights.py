"""
Weights service for handling survey weights and statistical computations
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import warnings
from scipy import stats
warnings.filterwarnings('ignore')

class WeightsService:
    """Service for survey weight handling and weighted statistics"""
    
    def __init__(self):
        self.weight_methods = {
            'design_weights': self._apply_design_weights,
            'post_stratification': self._apply_post_stratification,
            'raking': self._apply_raking
        }
    
    def detect_weight_column(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Optional[str]:
        """
        Auto-detect weight column in the dataset
        
        Args:
            df: DataFrame to analyze
            schema: Schema information
            
        Returns:
            Name of detected weight column or None
        """
        # Look for columns with 'weight' in the name
        weight_candidates = []
        
        for column in df.columns:
            col_lower = column.lower()
            col_info = schema.get("columns", {}).get(column, {})
            
            # Check column name patterns
            if any(pattern in col_lower for pattern in ['weight', 'wt', 'w_', 'sampling']):
                weight_candidates.append((column, 3))  # High priority
            
            # Check if column has weight role in schema
            if "weight" in col_info.get("potential_roles", []):
                weight_candidates.append((column, 2))  # Medium priority
            
            # Check numeric properties that suggest weights
            if col_info.get("data_type") == "numeric":
                min_val = col_info.get("min_value", 0)
                max_val = col_info.get("max_value", 1)
                
                # Weights are typically positive and > 0
                if min_val > 0 and max_val > 1:
                    weight_candidates.append((column, 1))  # Low priority
        
        # Return highest priority candidate
        if weight_candidates:
            weight_candidates.sort(key=lambda x: x[1], reverse=True)
            return weight_candidates[0][0]
        
        return None
    
    async def apply_design_weights(self, df: pd.DataFrame, weight_column: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply design weights from existing column
        
        Args:
            df: DataFrame with weight column
            weight_column: Name of the weight column
            schema: Schema information
            
        Returns:
            Dictionary with weights summary
        """
        if weight_column not in df.columns:
            raise ValueError(f"Weight column '{weight_column}' not found in dataset")
        
        weights = pd.to_numeric(df[weight_column], errors='coerce')
        
        # Validate weights
        validation_results = self._validate_weights(weights)
        
        if not validation_results["is_valid"]:
            raise ValueError(f"Invalid weights: {validation_results['errors']}")
        
        # Compute weight statistics
        summary = {
            "weights_column": weight_column,
            "method": "design_weights",
            "weight_stats": {
                "count": len(weights.dropna()),
                "mean": float(weights.mean()),
                "median": float(weights.median()),
                "min": float(weights.min()),
                "max": float(weights.max()),
                "std": float(weights.std()),
                "sum": float(weights.sum())
            },
            "effective_sample_size": self._compute_effective_sample_size(weights),
            "design_effect": self._compute_design_effect(weights),
            "validation": validation_results
        }
        
        return summary
    
    async def apply_post_stratification(self, df: pd.DataFrame, target_variables: List[str], 
                                      population_totals: Dict[str, float], schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply post-stratification weights
        
        Args:
            df: DataFrame to weight
            target_variables: Variables to use for stratification
            population_totals: Known population totals for each stratum
            schema: Schema information
            
        Returns:
            Dictionary with weights summary
        """
        # Create stratification groups
        strata_df = df[target_variables].copy()
        
        # Convert to string for grouping
        strata_df = strata_df.astype(str)
        strata_df['stratum'] = strata_df.apply(lambda x: '_'.join(x), axis=1)
        
        # Count sample sizes by stratum
        sample_counts = strata_df['stratum'].value_counts()
        
        # Compute post-stratification weights
        weights = np.ones(len(df))
        
        for stratum, sample_count in sample_counts.items():
            stratum_mask = strata_df['stratum'] == stratum
            
            # Get population total for this stratum
            pop_total = population_totals.get(stratum, sample_count)
            
            # Compute weight as population total / sample count
            weight_value = pop_total / sample_count
            weights[stratum_mask] = weight_value
        
        # Add weights column to dataframe
        df['post_strat_weights'] = weights
        
        summary = {
            "weights_column": "post_strat_weights",
            "method": "post_stratification",
            "target_variables": target_variables,
            "strata_count": len(sample_counts),
            "weight_stats": {
                "count": len(weights),
                "mean": float(np.mean(weights)),
                "median": float(np.median(weights)),
                "min": float(np.min(weights)),
                "max": float(np.max(weights)),
                "std": float(np.std(weights)),
                "sum": float(np.sum(weights))
            },
            "effective_sample_size": self._compute_effective_sample_size(pd.Series(weights)),
            "design_effect": self._compute_design_effect(pd.Series(weights))
        }
        
        return summary
    
    async def apply_raking(self, df: pd.DataFrame, target_variables: List[str], 
                          population_totals: Dict[str, float], schema: Dict[str, Any], 
                          max_iterations: int = 50, tolerance: float = 0.001) -> Dict[str, Any]:
        """
        Apply raking (iterative proportional fitting) weights
        
        Args:
            df: DataFrame to weight
            target_variables: Variables to use for raking
            population_totals: Known population totals
            schema: Schema information
            max_iterations: Maximum number of iterations
            tolerance: Convergence tolerance
            
        Returns:
            Dictionary with weights summary
        """
        # Initialize weights
        weights = np.ones(len(df))
        
        # Iterative proportional fitting
        for iteration in range(max_iterations):
            old_weights = weights.copy()
            
            # Adjust for each target variable
            for var in target_variables:
                if var in df.columns and var in population_totals:
                    # Compute current weighted totals by category
                    var_totals = df.groupby(var).apply(lambda x: np.sum(weights[x.index]))
                    
                    # Compute adjustment factors
                    for category, current_total in var_totals.items():
                        target_total = population_totals.get(f"{var}_{category}", current_total)
                        if current_total > 0:
                            adjustment = target_total / current_total
                            mask = df[var] == category
                            weights[mask] *= adjustment
            
            # Check convergence
            max_change = np.max(np.abs(weights - old_weights) / old_weights)
            if max_change < tolerance:
                break
        
        # Add weights column to dataframe
        df['raking_weights'] = weights
        
        summary = {
            "weights_column": "raking_weights",
            "method": "raking",
            "target_variables": target_variables,
            "iterations": iteration + 1,
            "converged": max_change < tolerance,
            "weight_stats": {
                "count": len(weights),
                "mean": float(np.mean(weights)),
                "median": float(np.median(weights)),
                "min": float(np.min(weights)),
                "max": float(np.max(weights)),
                "std": float(np.std(weights)),
                "sum": float(np.sum(weights))
            },
            "effective_sample_size": self._compute_effective_sample_size(pd.Series(weights)),
            "design_effect": self._compute_design_effect(pd.Series(weights))
        }
        
        return summary
    
    async def compute_weighted_statistics(self, df: pd.DataFrame, variables: List[str], 
                                        weight_column: str) -> Dict[str, Any]:
        """
        Compute weighted statistics for specified variables
        
        Args:
            df: DataFrame with data and weights
            variables: Variables to compute statistics for
            weight_column: Name of weight column
            
        Returns:
            Dictionary with weighted statistics
        """
        if weight_column not in df.columns:
            raise ValueError(f"Weight column '{weight_column}' not found")
        
        weights = pd.to_numeric(df[weight_column], errors='coerce')
        weighted_stats = {}
        
        for var in variables:
            if var not in df.columns:
                continue
            
            values = pd.to_numeric(df[var], errors='coerce')
            valid_mask = ~(values.isna() | weights.isna())
            
            if valid_mask.sum() == 0:
                continue
            
            valid_values = values[valid_mask]
            valid_weights = weights[valid_mask]
            
            # Compute weighted statistics
            weighted_mean = np.average(valid_values, weights=valid_weights)
            weighted_var = np.average((valid_values - weighted_mean)**2, weights=valid_weights)
            weighted_std = np.sqrt(weighted_var)
            
            # Weighted percentiles
            sorted_indices = np.argsort(valid_values)
            sorted_values = valid_values.iloc[sorted_indices]
            sorted_weights = valid_weights.iloc[sorted_indices]
            cumsum_weights = np.cumsum(sorted_weights)
            total_weight = cumsum_weights[-1]
            
            # Find percentiles
            percentiles = [0.25, 0.5, 0.75]
            weighted_percentiles = {}
            
            for p in percentiles:
                target_weight = p * total_weight
                idx = np.searchsorted(cumsum_weights, target_weight)
                if idx < len(sorted_values):
                    weighted_percentiles[f"p{int(p*100)}"] = float(sorted_values.iloc[idx])
                else:
                    weighted_percentiles[f"p{int(p*100)}"] = float(sorted_values.iloc[-1])
            
            weighted_stats[var] = {
                "count": int(valid_mask.sum()),
                "mean": float(weighted_mean),
                "std": float(weighted_std),
                "variance": float(weighted_var),
                "min": float(valid_values.min()),
                "max": float(valid_values.max()),
                **weighted_percentiles
            }
        
        return weighted_stats
    
    async def compute_unweighted_statistics(self, df: pd.DataFrame, variables: List[str]) -> Dict[str, Any]:
        """
        Compute unweighted statistics for comparison
        
        Args:
            df: DataFrame with data
            variables: Variables to compute statistics for
            
        Returns:
            Dictionary with unweighted statistics
        """
        unweighted_stats = {}
        
        for var in variables:
            if var not in df.columns:
                continue
            
            values = pd.to_numeric(df[var], errors='coerce')
            valid_values = values.dropna()
            
            if len(valid_values) == 0:
                continue
            
            unweighted_stats[var] = {
                "count": len(valid_values),
                "mean": float(valid_values.mean()),
                "std": float(valid_values.std()),
                "variance": float(valid_values.var()),
                "min": float(valid_values.min()),
                "max": float(valid_values.max()),
                "p25": float(valid_values.quantile(0.25)),
                "p50": float(valid_values.quantile(0.5)),
                "p75": float(valid_values.quantile(0.75))
            }
        
        return unweighted_stats
    
    async def compute_margins_of_error(self, df: pd.DataFrame, variables: List[str], 
                                     weight_column: str, confidence_level: float = 0.95) -> Dict[str, Any]:
        """
        Compute margins of error for weighted estimates
        
        Args:
            df: DataFrame with data and weights
            variables: Variables to compute margins of error for
            weight_column: Name of weight column
            confidence_level: Confidence level for margin of error
            
        Returns:
            Dictionary with margins of error
        """
        if weight_column not in df.columns:
            raise ValueError(f"Weight column '{weight_column}' not found")
        
        weights = pd.to_numeric(df[weight_column], errors='coerce')
        margins = {}
        
        # Get critical value for confidence level
        alpha = 1 - confidence_level
        z_score = stats.norm.ppf(1 - alpha/2)
        
        for var in variables:
            if var not in df.columns:
                continue
            
            values = pd.to_numeric(df[var], errors='coerce')
            valid_mask = ~(values.isna() | weights.isna())
            
            if valid_mask.sum() == 0:
                continue
            
            valid_values = values[valid_mask]
            valid_weights = weights[valid_mask]
            
            # Weighted mean and variance
            weighted_mean = np.average(valid_values, weights=valid_weights)
            weighted_var = np.average((valid_values - weighted_mean)**2, weights=valid_weights)
            
            # Effective sample size
            eff_n = self._compute_effective_sample_size(valid_weights)
            
            # Standard error
            se = np.sqrt(weighted_var / eff_n)
            
            # Margin of error
            moe = z_score * se
            
            margins[var] = {
                "margin_of_error": float(moe),
                "standard_error": float(se),
                "confidence_level": confidence_level,
                "effective_sample_size": eff_n,
                "confidence_interval": [
                    float(weighted_mean - moe),
                    float(weighted_mean + moe)
                ]
            }
        
        return margins
    
    def _validate_weights(self, weights: pd.Series) -> Dict[str, Any]:
        """Validate weight values"""
        validation = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Check for missing values
        if weights.isnull().any():
            validation["errors"].append("Weights contain missing values")
            validation["is_valid"] = False
        
        # Check for negative weights
        if (weights < 0).any():
            validation["errors"].append("Weights contain negative values")
            validation["is_valid"] = False
        
        # Check for zero weights
        if (weights == 0).any():
            validation["warnings"].append("Weights contain zero values")
        
        # Check for extreme weights (design effect > 10)
        design_effect = self._compute_design_effect(weights)
        if design_effect > 10:
            validation["warnings"].append(f"High design effect ({design_effect:.2f}) may indicate problematic weights")
        
        return validation
    
    def _compute_effective_sample_size(self, weights: pd.Series) -> float:
        """Compute effective sample size"""
        valid_weights = weights.dropna()
        if len(valid_weights) == 0:
            return 0
        
        sum_weights = valid_weights.sum()
        sum_weights_squared = (valid_weights ** 2).sum()
        
        if sum_weights_squared > 0:
            return float(sum_weights ** 2 / sum_weights_squared)
        else:
            return 0
    
    def _compute_design_effect(self, weights: pd.Series) -> float:
        """Compute design effect (deff)"""
        n = len(weights.dropna())
        eff_n = self._compute_effective_sample_size(weights)
        
        if eff_n > 0:
            return n / eff_n
        else:
            return 1.0
    
    async def preview_design_weights(self, df: pd.DataFrame, weight_column: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Preview design weights application"""
        if weight_column not in df.columns:
            return {"error": f"Weight column '{weight_column}' not found"}
        
        weights = pd.to_numeric(df[weight_column], errors='coerce')
        
        preview = {
            "weight_column": weight_column,
            "weight_distribution": {
                "count": len(weights.dropna()),
                "mean": float(weights.mean()),
                "median": float(weights.median()),
                "min": float(weights.min()),
                "max": float(weights.max()),
                "std": float(weights.std())
            },
            "validation": self._validate_weights(weights),
            "effective_sample_size": self._compute_effective_sample_size(weights),
            "design_effect": self._compute_design_effect(weights)
        }
        
        return preview
    
    async def preview_calibration_weights(self, df: pd.DataFrame, target_variables: List[str], 
                                        population_totals: Dict[str, float], schema: Dict[str, Any]) -> Dict[str, Any]:
        """Preview calibration weights (post-stratification/raking)"""
        preview = {
            "target_variables": target_variables,
            "available_variables": [col for col in target_variables if col in df.columns],
            "missing_variables": [col for col in target_variables if col not in df.columns],
            "sample_distributions": {},
            "population_totals": population_totals
        }
        
        # Compute sample distributions
        for var in target_variables:
            if var in df.columns:
                value_counts = df[var].value_counts()
                preview["sample_distributions"][var] = value_counts.to_dict()
        
        return preview
    
    def get_weight_recommendations(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Get recommendations for weight application"""
        recommendations = {
            "recommended_method": "design_weights",
            "detected_weight_columns": [],
            "considerations": [],
            "next_steps": []
        }
        
        # Detect potential weight columns
        weight_col = self.detect_weight_column(df, schema)
        if weight_col:
            recommendations["detected_weight_columns"].append(weight_col)
            recommendations["next_steps"].append(f"Use column '{weight_col}' for design weights")
        else:
            recommendations["recommended_method"] = "equal_weights"
            recommendations["considerations"].append("No weight column detected - consider using equal weights")
        
        # Check for stratification variables
        categorical_vars = [col for col, info in schema.get("columns", {}).items() 
                          if info.get("data_type") == "categorical" and info.get("unique_count", 0) < 20]
        
        if len(categorical_vars) >= 2:
            recommendations["considerations"].append("Multiple categorical variables available for stratification")
            recommendations["next_steps"].append("Consider post-stratification if population totals are known")
        
        return recommendations
    
    async def compute_weight_diagnostics(self, df: pd.DataFrame, weight_column: str) -> Dict[str, Any]:
        """Compute comprehensive weight diagnostics"""
        if weight_column not in df.columns:
            raise ValueError(f"Weight column '{weight_column}' not found")
        
        weights = pd.to_numeric(df[weight_column], errors='coerce')
        
        diagnostics = {
            "basic_stats": {
                "count": len(weights.dropna()),
                "mean": float(weights.mean()),
                "median": float(weights.median()),
                "min": float(weights.min()),
                "max": float(weights.max()),
                "std": float(weights.std()),
                "cv": float(weights.std() / weights.mean()) if weights.mean() != 0 else float('inf')
            },
            "quality_metrics": {
                "effective_sample_size": self._compute_effective_sample_size(weights),
                "design_effect": self._compute_design_effect(weights),
                "weight_efficiency": float(self._compute_effective_sample_size(weights) / len(weights.dropna())),
                "extreme_weights_count": int((weights > weights.mean() + 3*weights.std()).sum())
            },
            "distribution_analysis": {
                "percentiles": {
                    "p5": float(weights.quantile(0.05)),
                    "p10": float(weights.quantile(0.10)),
                    "p25": float(weights.quantile(0.25)),
                    "p75": float(weights.quantile(0.75)),
                    "p90": float(weights.quantile(0.90)),
                    "p95": float(weights.quantile(0.95))
                }
            },
            "recommendations": []
        }
        
        # Add recommendations based on diagnostics
        if diagnostics["quality_metrics"]["design_effect"] > 5:
            diagnostics["recommendations"].append("High design effect - consider weight trimming")
        
        if diagnostics["basic_stats"]["cv"] > 1:
            diagnostics["recommendations"].append("High weight variability - review weight construction")
        
        if diagnostics["quality_metrics"]["extreme_weights_count"] > 0:
            diagnostics["recommendations"].append("Extreme weights detected - investigate outliers")
        
        return diagnostics
    
    async def compare_weight_methods(self, df: pd.DataFrame, methods: List[str], schema: Dict[str, Any]) -> Dict[str, Any]:
        """Compare different weighting methods"""
        comparison = {
            "methods_compared": methods,
            "results": {},
            "recommendations": ""
        }
        
        # This would implement comparison logic between different weighting methods
        # For brevity, returning a placeholder structure
        
        for method in methods:
            comparison["results"][method] = {
                "effective_sample_size": 0,
                "design_effect": 0,
                "weight_efficiency": 0
            }
        
        return comparison

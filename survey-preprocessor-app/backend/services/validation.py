"""
Data validation service for rule-based checks and consistency validation
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple, Optional
import re
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

class ValidationService:
    """Service for data validation and consistency checking"""
    
    def __init__(self):
        self.validation_rules = {
            'range': self._validate_range,
            'pattern': self._validate_pattern,
            'uniqueness': self._validate_uniqueness,
            'consistency': self._validate_consistency,
            'completeness': self._validate_completeness,
            'referential': self._validate_referential_integrity,
            'business_logic': self._validate_business_logic
        }
    
    async def validate_data(self, df: pd.DataFrame, schema: Dict[str, Any], custom_rules: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Apply comprehensive data validation
        
        Args:
            df: DataFrame to validate
            schema: Schema information
            custom_rules: Additional user-defined validation rules
            
        Returns:
            Dictionary containing validation results
        """
        validation_results = {
            "overall_status": "passed",
            "rules_applied": [],
            "violations": {},
            "warnings": [],
            "summary": {
                "total_rules": 0,
                "passed_rules": 0,
                "failed_rules": 0,
                "total_violations": 0
            }
        }
        
        # Standard validation rules based on schema
        standard_rules = self._generate_standard_rules(schema)
        
        # Merge with custom rules if provided
        if custom_rules:
            rules_to_apply = {**standard_rules, **custom_rules}
        else:
            rules_to_apply = standard_rules
        
        validation_results["summary"]["total_rules"] = len(rules_to_apply)
        
        # Apply each validation rule
        for rule_name, rule_config in rules_to_apply.items():
            try:
                rule_type = rule_config.get("type")
                
                if rule_type in self.validation_rules:
                    violations = await self.validation_rules[rule_type](df, rule_config)
                    
                    validation_results["rules_applied"].append(rule_name)
                    
                    if violations:
                        validation_results["violations"][rule_name] = violations
                        validation_results["summary"]["failed_rules"] += 1
                        validation_results["summary"]["total_violations"] += len(violations)
                        validation_results["overall_status"] = "failed"
                    else:
                        validation_results["summary"]["passed_rules"] += 1
                
            except Exception as e:
                validation_results["warnings"].append(f"Error applying rule '{rule_name}': {str(e)}")
        
        return validation_results
    
    async def preview_validation(self, df: pd.DataFrame, schema: Dict[str, Any], custom_rules: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Preview validation rules without executing them
        
        Returns:
            Dictionary with information about rules that would be applied
        """
        standard_rules = self._generate_standard_rules(schema)
        
        if custom_rules:
            all_rules = {**standard_rules, **custom_rules}
        else:
            all_rules = standard_rules
        
        preview = {
            "rules_to_apply": [],
            "estimated_execution_time": "< 1 minute",
            "potential_issues": []
        }
        
        for rule_name, rule_config in all_rules.items():
            rule_info = {
                "name": rule_name,
                "type": rule_config.get("type"),
                "description": rule_config.get("description", ""),
                "columns_affected": rule_config.get("columns", []),
                "severity": rule_config.get("severity", "medium")
            }
            preview["rules_to_apply"].append(rule_info)
        
        # Estimate potential issues
        for column in df.columns:
            col_info = schema.get("columns", {}).get(column, {})
            
            if col_info.get("has_missing") and col_info.get("missing_percentage", 0) > 20:
                preview["potential_issues"].append(f"Column '{column}' has high missing rate")
            
            if col_info.get("data_type") == "categorical" and col_info.get("unique_count", 0) > 100:
                preview["potential_issues"].append(f"Column '{column}' has very high cardinality")
        
        return preview
    
    def _generate_standard_rules(self, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Generate standard validation rules based on schema"""
        rules = {}
        
        for column, col_info in schema.get("columns", {}).items():
            data_type = col_info.get("data_type")
            
            # Range validation for numeric columns
            if data_type == "numeric":
                if "min_value" in col_info and "max_value" in col_info:
                    rules[f"{column}_range"] = {
                        "type": "range",
                        "column": column,
                        "min_value": col_info["min_value"],
                        "max_value": col_info["max_value"],
                        "description": f"Validate {column} is within expected range"
                    }
                
                # Check for negative values where not expected
                if col_info.get("has_negative", False) == False and "weight" in column.lower():
                    rules[f"{column}_positive"] = {
                        "type": "range",
                        "column": column,
                        "min_value": 0,
                        "description": f"Validate {column} contains only positive values"
                    }
            
            # Pattern validation for categorical columns
            if data_type == "categorical":
                # Example: validate ID patterns
                if "id" in column.lower():
                    rules[f"{column}_pattern"] = {
                        "type": "pattern",
                        "column": column,
                        "pattern": r"^[A-Za-z0-9_-]+$",
                        "description": f"Validate {column} follows ID pattern"
                    }
            
            # Uniqueness validation for potential ID columns
            if "identifier" in col_info.get("potential_roles", []):
                rules[f"{column}_uniqueness"] = {
                    "type": "uniqueness",
                    "column": column,
                    "description": f"Validate {column} values are unique"
                }
            
            # Completeness validation for critical columns
            if "weight" in column.lower() or "target" in col_info.get("potential_roles", []):
                rules[f"{column}_completeness"] = {
                    "type": "completeness",
                    "column": column,
                    "max_missing_percentage": 5,
                    "description": f"Validate {column} has minimal missing values"
                }
        
        # Cross-column consistency rules
        rules["duplicate_rows"] = {
            "type": "consistency",
            "check": "duplicates",
            "description": "Check for duplicate rows in dataset"
        }
        
        return rules
    
    async def _validate_range(self, df: pd.DataFrame, rule_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate values are within specified range"""
        violations = []
        column = rule_config["column"]
        
        if column not in df.columns:
            return violations
        
        min_val = rule_config.get("min_value")
        max_val = rule_config.get("max_value")
        
        numeric_series = pd.to_numeric(df[column], errors='coerce')
        
        if min_val is not None:
            below_min = numeric_series < min_val
            violations.extend([
                {
                    "row_index": idx,
                    "column": column,
                    "value": val,
                    "violation_type": "below_minimum",
                    "expected": f">= {min_val}"
                }
                for idx, val in numeric_series[below_min].items()
            ])
        
        if max_val is not None:
            above_max = numeric_series > max_val
            violations.extend([
                {
                    "row_index": idx,
                    "column": column,
                    "value": val,
                    "violation_type": "above_maximum",
                    "expected": f"<= {max_val}"
                }
                for idx, val in numeric_series[above_max].items()
            ])
        
        return violations
    
    async def _validate_pattern(self, df: pd.DataFrame, rule_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate values match specified pattern"""
        violations = []
        column = rule_config["column"]
        pattern = rule_config["pattern"]
        
        if column not in df.columns:
            return violations
        
        pattern_regex = re.compile(pattern)
        
        for idx, value in df[column].dropna().items():
            if not pattern_regex.match(str(value)):
                violations.append({
                    "row_index": idx,
                    "column": column,
                    "value": value,
                    "violation_type": "pattern_mismatch",
                    "expected": f"Match pattern: {pattern}"
                })
        
        return violations
    
    async def _validate_uniqueness(self, df: pd.DataFrame, rule_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate column values are unique"""
        violations = []
        column = rule_config["column"]
        
        if column not in df.columns:
            return violations
        
        # Find duplicate values
        duplicates = df[df.duplicated(subset=[column], keep=False)]
        
        for idx, row in duplicates.iterrows():
            violations.append({
                "row_index": idx,
                "column": column,
                "value": row[column],
                "violation_type": "duplicate_value",
                "expected": "Unique value"
            })
        
        return violations
    
    async def _validate_consistency(self, df: pd.DataFrame, rule_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate data consistency"""
        violations = []
        check_type = rule_config.get("check")
        
        if check_type == "duplicates":
            # Check for duplicate rows
            duplicate_rows = df[df.duplicated(keep=False)]
            
            for idx, row in duplicate_rows.iterrows():
                violations.append({
                    "row_index": idx,
                    "violation_type": "duplicate_row",
                    "expected": "Unique row"
                })
        
        elif check_type == "logical_consistency":
            # Example: Check if start_date <= end_date
            start_col = rule_config.get("start_column")
            end_col = rule_config.get("end_column")
            
            if start_col in df.columns and end_col in df.columns:
                inconsistent = df[pd.to_datetime(df[start_col], errors='coerce') > pd.to_datetime(df[end_col], errors='coerce')]
                
                for idx, row in inconsistent.iterrows():
                    violations.append({
                        "row_index": idx,
                        "columns": [start_col, end_col],
                        "values": [row[start_col], row[end_col]],
                        "violation_type": "logical_inconsistency",
                        "expected": f"{start_col} <= {end_col}"
                    })
        
        return violations
    
    async def _validate_completeness(self, df: pd.DataFrame, rule_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate data completeness"""
        violations = []
        column = rule_config["column"]
        max_missing_pct = rule_config.get("max_missing_percentage", 10)
        
        if column not in df.columns:
            return violations
        
        missing_count = df[column].isnull().sum()
        missing_percentage = (missing_count / len(df)) * 100
        
        if missing_percentage > max_missing_pct:
            violations.append({
                "column": column,
                "violation_type": "excessive_missing_values",
                "missing_count": missing_count,
                "missing_percentage": missing_percentage,
                "expected": f"<= {max_missing_pct}% missing"
            })
        
        return violations
    
    async def _validate_referential_integrity(self, df: pd.DataFrame, rule_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate referential integrity between columns"""
        violations = []
        # Implementation for referential integrity checks
        # This would be used for relationships between columns or external references
        return violations
    
    async def _validate_business_logic(self, df: pd.DataFrame, rule_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate custom business logic rules"""
        violations = []
        logic_type = rule_config.get("logic_type")
        
        if logic_type == "survey_logic":
            # Example: Survey skip pattern validation
            # If question A is answered "No", then question B should be empty
            trigger_col = rule_config.get("trigger_column")
            trigger_val = rule_config.get("trigger_value")
            dependent_col = rule_config.get("dependent_column")
            expected_val = rule_config.get("expected_value")
            
            if all(col in df.columns for col in [trigger_col, dependent_col]):
                invalid_rows = df[
                    (df[trigger_col] == trigger_val) & 
                    (df[dependent_col] != expected_val)
                ]
                
                for idx, row in invalid_rows.iterrows():
                    violations.append({
                        "row_index": idx,
                        "violation_type": "skip_pattern_violation",
                        "trigger_column": trigger_col,
                        "trigger_value": row[trigger_col],
                        "dependent_column": dependent_col,
                        "actual_value": row[dependent_col],
                        "expected_value": expected_val
                    })
        
        return violations

"""
File handling utilities for CSV and Excel processing
"""

import pandas as pd
import io
from fastapi import UploadFile, HTTPException
from typing import Union
import chardet

class FileHandler:
    """Handle file reading and basic processing for CSV and Excel files"""
    
    def __init__(self):
        self.supported_formats = ['.csv', '.xlsx', '.xls']
    
    async def read_file(self, file: UploadFile) -> pd.DataFrame:
        """
        Read uploaded file and return pandas DataFrame
        
        Args:
            file: UploadFile object from FastAPI
            
        Returns:
            pd.DataFrame: Parsed data
        """
        try:
            # Read file content
            content = await file.read()
            
            # Determine file type and read accordingly
            if file.filename.endswith('.csv'):
                return await self._read_csv(content)
            elif file.filename.endswith(('.xlsx', '.xls')):
                return await self._read_excel(content)
            else:
                raise HTTPException(status_code=400, detail="Unsupported file format")
                
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error reading file: {str(e)}")
    
    async def _read_csv(self, content: bytes) -> pd.DataFrame:
        """Read CSV content with encoding detection"""
        try:
            # Detect encoding
            detected = chardet.detect(content)
            encoding = detected['encoding'] if detected['confidence'] > 0.7 else 'utf-8'
            
            # Try reading with detected encoding
            try:
                df = pd.read_csv(io.StringIO(content.decode(encoding)))
            except UnicodeDecodeError:
                # Fallback to common encodings
                for fallback_encoding in ['utf-8', 'latin-1', 'cp1252']:
                    try:
                        df = pd.read_csv(io.StringIO(content.decode(fallback_encoding)))
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    raise HTTPException(status_code=400, detail="Unable to decode CSV file")
            
            # Basic validation
            if df.empty:
                raise HTTPException(status_code=400, detail="CSV file is empty")
            
            return df
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error parsing CSV: {str(e)}")
    
    async def _read_excel(self, content: bytes) -> pd.DataFrame:
        """Read Excel content"""
        try:
            # Read Excel file
            df = pd.read_excel(io.BytesIO(content))
            
            # Basic validation
            if df.empty:
                raise HTTPException(status_code=400, detail="Excel file is empty")
            
            return df
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error parsing Excel: {str(e)}")
    
    def validate_dataframe(self, df: pd.DataFrame) -> dict:
        """
        Validate DataFrame and return summary statistics
        
        Args:
            df: pandas DataFrame to validate
            
        Returns:
            dict: Validation summary
        """
        validation_summary = {
            "is_valid": True,
            "issues": [],
            "warnings": [],
            "stats": {
                "rows": len(df),
                "columns": len(df.columns),
                "memory_usage_mb": round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2),
                "missing_values": df.isnull().sum().sum(),
                "duplicate_rows": df.duplicated().sum()
            }
        }
        
        # Check for issues
        if df.empty:
            validation_summary["is_valid"] = False
            validation_summary["issues"].append("DataFrame is empty")
        
        if len(df.columns) == 0:
            validation_summary["is_valid"] = False
            validation_summary["issues"].append("No columns found")
        
        # Check for warnings
        if validation_summary["stats"]["missing_values"] > 0:
            missing_percent = round(validation_summary["stats"]["missing_values"] / (len(df) * len(df.columns)) * 100, 2)
            validation_summary["warnings"].append(f"Contains {missing_percent}% missing values")
        
        if validation_summary["stats"]["duplicate_rows"] > 0:
            validation_summary["warnings"].append(f"Contains {validation_summary['stats']['duplicate_rows']} duplicate rows")
        
        # Check for unnamed columns
        unnamed_cols = [col for col in df.columns if 'Unnamed:' in str(col)]
        if unnamed_cols:
            validation_summary["warnings"].append(f"Contains {len(unnamed_cols)} unnamed columns")
        
        return validation_summary
    
    def clean_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean column names by removing special characters and standardizing format
        
        Args:
            df: pandas DataFrame
            
        Returns:
            pd.DataFrame: DataFrame with cleaned column names
        """
        df_cleaned = df.copy()
        
        # Clean column names
        df_cleaned.columns = df_cleaned.columns.str.strip()  # Remove leading/trailing spaces
        df_cleaned.columns = df_cleaned.columns.str.replace(r'[^\w\s]', '_', regex=True)  # Replace special chars
        df_cleaned.columns = df_cleaned.columns.str.replace(r'\s+', '_', regex=True)  # Replace spaces with underscores
        df_cleaned.columns = df_cleaned.columns.str.lower()  # Convert to lowercase
        
        # Handle duplicate column names
        cols = pd.Series(df_cleaned.columns)
        for dup in cols[cols.duplicated()].unique():
            cols[cols[cols == dup].index.values.tolist()] = [dup + '_' + str(i) if i != 0 else dup for i in range(sum(cols == dup))]
        df_cleaned.columns = cols
        
        return df_cleaned

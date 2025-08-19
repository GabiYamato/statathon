"""
Report generation utilities for creating PDF and HTML reports
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
import os
import uuid
from datetime import datetime
from jinja2 import Template, Environment, FileSystemLoader
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
import base64
from io import BytesIO
import warnings
warnings.filterwarnings('ignore')

class ReportGenerator:
    """Generate automated reports for survey data preprocessing"""
    
    def __init__(self):
        self.output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "reports", "outputs")
        self.template_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "reports", "templates")
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.template_dir, exist_ok=True)
        
        # Set up styling
        plt.style.use('default')
        sns.set_palette("husl")
    
    async def generate_comprehensive_report(self, df: pd.DataFrame, schema: Dict[str, Any], 
                                          processing_log: List[Dict], output_format: str = "html",
                                          include_visualizations: bool = True, 
                                          include_raw_data: bool = False) -> str:
        """
        Generate comprehensive preprocessing report
        
        Args:
            df: Processed DataFrame
            schema: Schema information
            processing_log: Log of processing steps
            output_format: Output format (html/pdf)
            include_visualizations: Whether to include charts
            include_raw_data: Whether to include raw data sample
            
        Returns:
            Path to generated report
        """
        report_data = {
            "title": "Survey Data Preprocessing Report",
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "dataset_info": self._get_dataset_info(df, schema),
            "processing_summary": self._get_processing_summary(processing_log),
            "data_quality_assessment": self._assess_data_quality(df, schema),
            "column_analysis": self._analyze_columns(df, schema),
            "processing_steps": processing_log,
            "recommendations": self._generate_recommendations(df, schema, processing_log)
        }
        
        if include_visualizations:
            report_data["visualizations"] = await self._generate_visualizations(df, schema)
        
        if include_raw_data:
            report_data["data_sample"] = df.head(20).to_dict('records')
        
        # Generate report file
        report_filename = f"comprehensive_report_{uuid.uuid4().hex[:8]}.{output_format}"
        report_path = os.path.join(self.output_dir, report_filename)
        
        if output_format == "html":
            await self._generate_html_report(report_data, report_path, "comprehensive")
        elif output_format == "pdf":
            await self._generate_pdf_report(report_data, report_path, "comprehensive")
        else:
            raise ValueError(f"Unsupported output format: {output_format}")
        
        return report_path
    
    async def generate_summary_report(self, df: pd.DataFrame, schema: Dict[str, Any], 
                                    processing_log: List[Dict], output_format: str = "html") -> str:
        """Generate summary report with key metrics"""
        report_data = {
            "title": "Survey Data Processing Summary",
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "dataset_info": self._get_dataset_info(df, schema),
            "processing_summary": self._get_processing_summary(processing_log),
            "key_metrics": self._get_key_metrics(df, schema),
            "quality_score": self._calculate_quality_score(df, schema)
        }
        
        report_filename = f"summary_report_{uuid.uuid4().hex[:8]}.{output_format}"
        report_path = os.path.join(self.output_dir, report_filename)
        
        if output_format == "html":
            await self._generate_html_report(report_data, report_path, "summary")
        elif output_format == "pdf":
            await self._generate_pdf_report(report_data, report_path, "summary")
        
        return report_path
    
    async def generate_diagnostic_report(self, df: pd.DataFrame, schema: Dict[str, Any], 
                                       processing_log: List[Dict], output_format: str = "html") -> str:
        """Generate diagnostic report focusing on data quality issues"""
        report_data = {
            "title": "Data Quality Diagnostic Report",
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "quality_assessment": self._assess_data_quality(df, schema),
            "missing_values_analysis": self._analyze_missing_values(df),
            "outlier_analysis": self._analyze_outliers(df, schema),
            "consistency_checks": self._check_consistency(df, schema),
            "recommendations": self._generate_quality_recommendations(df, schema)
        }
        
        # Add diagnostic visualizations
        report_data["diagnostic_charts"] = await self._generate_diagnostic_charts(df, schema)
        
        report_filename = f"diagnostic_report_{uuid.uuid4().hex[:8]}.{output_format}"
        report_path = os.path.join(self.output_dir, report_filename)
        
        if output_format == "html":
            await self._generate_html_report(report_data, report_path, "diagnostic")
        elif output_format == "pdf":
            await self._generate_pdf_report(report_data, report_path, "diagnostic")
        
        return report_path
    
    def _get_dataset_info(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Extract basic dataset information"""
        return {
            "filename": schema.get("metadata", {}).get("filename", "Unknown"),
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "memory_usage_mb": round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2),
            "data_types": df.dtypes.value_counts().to_dict(),
            "upload_timestamp": schema.get("metadata", {}).get("upload_timestamp", "Unknown")
        }
    
    def _get_processing_summary(self, processing_log: List[Dict]) -> Dict[str, Any]:
        """Summarize processing steps"""
        step_counts = {}
        for log_entry in processing_log:
            step = log_entry.get("step", "unknown")
            step_counts[step] = step_counts.get(step, 0) + 1
        
        return {
            "total_steps": len(processing_log),
            "step_breakdown": step_counts,
            "processing_time": self._calculate_processing_time(processing_log),
            "last_updated": processing_log[-1].get("timestamp") if processing_log else "Unknown"
        }
    
    def _assess_data_quality(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Assess overall data quality"""
        total_cells = len(df) * len(df.columns)
        missing_cells = df.isnull().sum().sum()
        duplicate_rows = df.duplicated().sum()
        
        quality_score = max(0, 100 - (missing_cells/total_cells*100*2) - (duplicate_rows/len(df)*100*3))
        
        return {
            "overall_score": round(quality_score, 1),
            "completeness": {
                "missing_cells": int(missing_cells),
                "missing_percentage": round((missing_cells / total_cells) * 100, 2),
                "complete_rows": int(len(df) - df.isnull().any(axis=1).sum())
            },
            "uniqueness": {
                "duplicate_rows": int(duplicate_rows),
                "duplicate_percentage": round((duplicate_rows / len(df)) * 100, 2),
                "unique_rows": int(len(df) - duplicate_rows)
            },
            "consistency": {
                "data_type_issues": self._count_data_type_issues(df, schema),
                "format_issues": self._count_format_issues(df, schema)
            }
        }
    
    def _analyze_columns(self, df: pd.DataFrame, schema: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze individual columns"""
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
                "unique_percentage": round((series.nunique() / len(series)) * 100, 2)
            }
            
            # Add type-specific analysis
            if col_info.get("data_type") == "numeric":
                numeric_series = pd.to_numeric(series, errors='coerce')
                analysis.update({
                    "min_value": float(numeric_series.min()) if not numeric_series.empty else None,
                    "max_value": float(numeric_series.max()) if not numeric_series.empty else None,
                    "mean": float(numeric_series.mean()) if not numeric_series.empty else None,
                    "median": float(numeric_series.median()) if not numeric_series.empty else None,
                    "std": float(numeric_series.std()) if not numeric_series.empty else None
                })
            elif col_info.get("data_type") == "categorical":
                value_counts = series.value_counts().head(5)
                analysis["top_values"] = value_counts.to_dict()
            
            column_analysis.append(analysis)
        
        return column_analysis
    
    async def _generate_visualizations(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, str]:
        """Generate visualization charts as base64 encoded images"""
        visualizations = {}
        
        # Data completeness heatmap
        if len(df.columns) <= 20:  # Only for manageable number of columns
            visualizations["completeness_heatmap"] = self._create_completeness_heatmap(df)
        
        # Distribution plots for numeric columns
        numeric_columns = [col for col, info in schema.get("columns", {}).items() 
                          if info.get("data_type") == "numeric"]
        
        if numeric_columns:
            visualizations["numeric_distributions"] = self._create_distribution_plots(df, numeric_columns[:6])
        
        # Missing values bar chart
        visualizations["missing_values_chart"] = self._create_missing_values_chart(df)
        
        return visualizations
    
    async def _generate_diagnostic_charts(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, str]:
        """Generate diagnostic-specific charts"""
        charts = {}
        
        # Missing values pattern
        charts["missing_pattern"] = self._create_missing_pattern_chart(df)
        
        # Data type distribution
        charts["data_types"] = self._create_data_type_chart(schema)
        
        # Quality score breakdown
        charts["quality_breakdown"] = self._create_quality_breakdown_chart(df, schema)
        
        return charts
    
    def _create_completeness_heatmap(self, df: pd.DataFrame) -> str:
        """Create heatmap showing data completeness"""
        plt.figure(figsize=(12, 8))
        
        # Calculate missing values matrix
        missing_matrix = df.isnull()
        
        # Create heatmap
        sns.heatmap(missing_matrix, cbar=True, cmap='RdYlBu_r', 
                   yticklabels=False, xticklabels=True)
        plt.title('Data Completeness Heatmap', fontsize=14, fontweight='bold')
        plt.xlabel('Columns')
        plt.ylabel('Rows')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        return self._fig_to_base64()
    
    def _create_distribution_plots(self, df: pd.DataFrame, columns: List[str]) -> str:
        """Create distribution plots for numeric columns"""
        n_cols = min(3, len(columns))
        n_rows = (len(columns) + n_cols - 1) // n_cols
        
        fig, axes = plt.subplots(n_rows, n_cols, figsize=(15, 5*n_rows))
        if n_rows == 1 and n_cols == 1:
            axes = [axes]
        elif n_rows == 1:
            axes = axes
        else:
            axes = axes.flatten()
        
        for i, column in enumerate(columns):
            if i < len(axes):
                numeric_data = pd.to_numeric(df[column], errors='coerce').dropna()
                if not numeric_data.empty:
                    axes[i].hist(numeric_data, bins=30, alpha=0.7, color='skyblue', edgecolor='black')
                    axes[i].set_title(f'Distribution of {column}', fontweight='bold')
                    axes[i].set_xlabel(column)
                    axes[i].set_ylabel('Frequency')
                    axes[i].grid(True, alpha=0.3)
        
        # Hide unused subplots
        for i in range(len(columns), len(axes)):
            axes[i].set_visible(False)
        
        plt.tight_layout()
        return self._fig_to_base64()
    
    def _create_missing_values_chart(self, df: pd.DataFrame) -> str:
        """Create bar chart of missing values by column"""
        missing_counts = df.isnull().sum()
        missing_percentages = (missing_counts / len(df)) * 100
        
        # Filter columns with missing values
        has_missing = missing_percentages[missing_percentages > 0].sort_values(ascending=True)
        
        if len(has_missing) == 0:
            # Create a simple message plot
            plt.figure(figsize=(8, 4))
            plt.text(0.5, 0.5, 'No Missing Values Found', ha='center', va='center', 
                    fontsize=16, fontweight='bold')
            plt.xlim(0, 1)
            plt.ylim(0, 1)
            plt.axis('off')
        else:
            plt.figure(figsize=(10, max(6, len(has_missing) * 0.4)))
            bars = plt.barh(range(len(has_missing)), has_missing.values, color='coral')
            plt.yticks(range(len(has_missing)), has_missing.index)
            plt.xlabel('Missing Percentage (%)')
            plt.title('Missing Values by Column', fontsize=14, fontweight='bold')
            plt.grid(True, alpha=0.3, axis='x')
            
            # Add percentage labels on bars
            for i, bar in enumerate(bars):
                width = bar.get_width()
                plt.text(width + 0.1, bar.get_y() + bar.get_height()/2, 
                        f'{width:.1f}%', ha='left', va='center')
        
        plt.tight_layout()
        return self._fig_to_base64()
    
    def _create_missing_pattern_chart(self, df: pd.DataFrame) -> str:
        """Create chart showing missing value patterns"""
        # Calculate missing value combinations
        missing_pattern = df.isnull().groupby(df.isnull().apply(tuple, axis=1)).size()
        top_patterns = missing_pattern.head(10)
        
        plt.figure(figsize=(10, 6))
        
        if len(top_patterns) > 1:
            pattern_labels = [f"Pattern {i+1}" for i in range(len(top_patterns))]
            plt.bar(pattern_labels, top_patterns.values, color='lightcoral')
            plt.title('Top Missing Value Patterns', fontsize=14, fontweight='bold')
            plt.xlabel('Missing Pattern')
            plt.ylabel('Count')
            plt.xticks(rotation=45)
        else:
            plt.text(0.5, 0.5, 'Uniform Missing Pattern', ha='center', va='center', 
                    fontsize=16, fontweight='bold')
            plt.xlim(0, 1)
            plt.ylim(0, 1)
            plt.axis('off')
        
        plt.tight_layout()
        return self._fig_to_base64()
    
    def _create_data_type_chart(self, schema: Dict[str, Any]) -> str:
        """Create pie chart of data types"""
        type_counts = {}
        for col_info in schema.get("columns", {}).values():
            data_type = col_info.get("data_type", "unknown")
            type_counts[data_type] = type_counts.get(data_type, 0) + 1
        
        plt.figure(figsize=(8, 6))
        colors = ['lightblue', 'lightgreen', 'lightcoral', 'lightyellow', 'lightpink']
        plt.pie(type_counts.values(), labels=type_counts.keys(), autopct='%1.1f%%', 
                colors=colors[:len(type_counts)])
        plt.title('Data Types Distribution', fontsize=14, fontweight='bold')
        plt.axis('equal')
        
        return self._fig_to_base64()
    
    def _create_quality_breakdown_chart(self, df: pd.DataFrame, schema: Dict[str, Any]) -> str:
        """Create chart showing quality metrics breakdown"""
        quality_metrics = self._assess_data_quality(df, schema)
        
        categories = ['Completeness', 'Uniqueness', 'Consistency']
        scores = [
            100 - quality_metrics["completeness"]["missing_percentage"],
            100 - quality_metrics["uniqueness"]["duplicate_percentage"],
            90  # Placeholder for consistency score
        ]
        
        plt.figure(figsize=(8, 6))
        bars = plt.bar(categories, scores, color=['lightgreen', 'lightblue', 'lightcoral'])
        plt.ylim(0, 100)
        plt.ylabel('Quality Score (%)')
        plt.title('Data Quality Breakdown', fontsize=14, fontweight='bold')
        plt.grid(True, alpha=0.3, axis='y')
        
        # Add score labels on bars
        for bar, score in zip(bars, scores):
            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1, 
                    f'{score:.1f}%', ha='center', va='bottom', fontweight='bold')
        
        plt.tight_layout()
        return self._fig_to_base64()
    
    def _fig_to_base64(self) -> str:
        """Convert matplotlib figure to base64 string"""
        buffer = BytesIO()
        plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.read()).decode('utf-8')
        plt.close()
        return f"data:image/png;base64,{image_base64}"
    
    async def _generate_html_report(self, report_data: Dict[str, Any], output_path: str, template_type: str):
        """Generate HTML report using Jinja2 template"""
        html_template = self._get_html_template(template_type)
        
        html_content = html_template.render(**report_data)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
    
    async def _generate_pdf_report(self, report_data: Dict[str, Any], output_path: str, template_type: str):
        """Generate PDF report (placeholder - would use weasyprint or similar)"""
        # For now, generate HTML and note that PDF conversion would be implemented
        html_path = output_path.replace('.pdf', '.html')
        await self._generate_html_report(report_data, html_path, template_type)
        
        # In a full implementation, you would convert HTML to PDF here
        # For now, just copy the HTML file
        import shutil
        shutil.copy(html_path, output_path.replace('.pdf', '_pdf_placeholder.html'))
    
    def _get_html_template(self, template_type: str) -> Template:
        """Get HTML template for report type"""
        template_content = self._get_base_html_template()
        return Template(template_content)
    
    def _get_base_html_template(self) -> str:
        """Get base HTML template"""
        return '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        body { font-family: 'Courier New', monospace; margin: 0; padding: 20px; background: white; color: black; }
        .header { border-bottom: 2px solid black; padding-bottom: 10px; margin-bottom: 20px; }
        .section { margin: 20px 0; padding: 15px; border: 1px solid black; }
        .metric { display: inline-block; margin: 10px; padding: 10px; border: 1px solid black; }
        .chart { text-align: center; margin: 20px 0; }
        table { border-collapse: collapse; width: 100%; margin: 10px 0; }
        th, td { border: 1px solid black; padding: 8px; text-align: left; }
        th { background-color: #f0f0f0; font-weight: bold; }
        .quality-score { font-size: 24px; font-weight: bold; text-align: center; padding: 20px; }
        .recommendations { background-color: #f9f9f9; }
        h1, h2, h3 { color: black; }
    </style>
</head>
<body>
    <div class="header">
        <h1>{{ title }}</h1>
        <p><strong>Generated:</strong> {{ generated_at }}</p>
        {% if dataset_info %}
        <p><strong>Dataset:</strong> {{ dataset_info.filename }} ({{ dataset_info.total_rows }} rows, {{ dataset_info.total_columns }} columns)</p>
        {% endif %}
    </div>

    {% if quality_score is defined %}
    <div class="section">
        <h2>Overall Quality Score</h2>
        <div class="quality-score">{{ quality_score }}%</div>
    </div>
    {% endif %}

    {% if dataset_info %}
    <div class="section">
        <h2>Dataset Information</h2>
        <div class="metric"><strong>Rows:</strong> {{ dataset_info.total_rows }}</div>
        <div class="metric"><strong>Columns:</strong> {{ dataset_info.total_columns }}</div>
        <div class="metric"><strong>Memory:</strong> {{ dataset_info.memory_usage_mb }} MB</div>
    </div>
    {% endif %}

    {% if processing_summary %}
    <div class="section">
        <h2>Processing Summary</h2>
        <p><strong>Total Steps:</strong> {{ processing_summary.total_steps }}</p>
        <table>
            <tr><th>Step Type</th><th>Count</th></tr>
            {% for step, count in processing_summary.step_breakdown.items() %}
            <tr><td>{{ step }}</td><td>{{ count }}</td></tr>
            {% endfor %}
        </table>
    </div>
    {% endif %}

    {% if data_quality_assessment %}
    <div class="section">
        <h2>Data Quality Assessment</h2>
        <h3>Completeness</h3>
        <p>Missing Cells: {{ data_quality_assessment.completeness.missing_cells }} ({{ data_quality_assessment.completeness.missing_percentage }}%)</p>
        
        <h3>Uniqueness</h3>
        <p>Duplicate Rows: {{ data_quality_assessment.uniqueness.duplicate_rows }} ({{ data_quality_assessment.uniqueness.duplicate_percentage }}%)</p>
    </div>
    {% endif %}

    {% if column_analysis %}
    <div class="section">
        <h2>Column Analysis</h2>
        <table>
            <tr><th>Column</th><th>Type</th><th>Missing %</th><th>Unique Count</th></tr>
            {% for col in column_analysis %}
            <tr>
                <td>{{ col.name }}</td>
                <td>{{ col.data_type }}</td>
                <td>{{ col.missing_percentage }}%</td>
                <td>{{ col.unique_count }}</td>
            </tr>
            {% endfor %}
        </table>
    </div>
    {% endif %}

    {% if visualizations %}
    <div class="section">
        <h2>Visualizations</h2>
        {% for chart_name, chart_data in visualizations.items() %}
        <div class="chart">
            <h3>{{ chart_name.replace('_', ' ').title() }}</h3>
            <img src="{{ chart_data }}" alt="{{ chart_name }}" style="max-width: 100%; height: auto;">
        </div>
        {% endfor %}
    </div>
    {% endif %}

    {% if recommendations %}
    <div class="section recommendations">
        <h2>Recommendations</h2>
        <ul>
        {% for rec in recommendations %}
            <li>{{ rec }}</li>
        {% endfor %}
        </ul>
    </div>
    {% endif %}

    <div class="section">
        <p><em>Report generated by Survey Data Preprocessor v1.0</em></p>
    </div>
</body>
</html>
        '''
    
    def _generate_recommendations(self, df: pd.DataFrame, schema: Dict[str, Any], processing_log: List[Dict]) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        # Check data quality issues
        missing_percentage = (df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100
        if missing_percentage > 10:
            recommendations.append(f"Consider imputation strategies for {missing_percentage:.1f}% missing values")
        
        duplicate_percentage = (df.duplicated().sum() / len(df)) * 100
        if duplicate_percentage > 5:
            recommendations.append(f"Remove {duplicate_percentage:.1f}% duplicate rows")
        
        # Check for potential improvements
        numeric_cols = [col for col, info in schema.get("columns", {}).items() 
                       if info.get("data_type") == "numeric"]
        if len(numeric_cols) > 5:
            recommendations.append("Consider dimensionality reduction for large number of numeric variables")
        
        # Check processing steps
        steps_applied = [log.get("step") for log in processing_log]
        if "outlier_handling" not in steps_applied:
            recommendations.append("Consider outlier detection and handling for numeric variables")
        
        if not recommendations:
            recommendations.append("Data quality appears good - ready for analysis")
        
        return recommendations
    
    def _get_key_metrics(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Get key metrics for summary report"""
        return {
            "completeness_rate": round(100 - (df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100, 1),
            "uniqueness_rate": round(100 - (df.duplicated().sum() / len(df)) * 100, 1),
            "numeric_columns": len([col for col, info in schema.get("columns", {}).items() 
                                  if info.get("data_type") == "numeric"]),
            "categorical_columns": len([col for col, info in schema.get("columns", {}).items() 
                                      if info.get("data_type") == "categorical"])
        }
    
    def _calculate_quality_score(self, df: pd.DataFrame, schema: Dict[str, Any]) -> float:
        """Calculate overall quality score"""
        quality_assessment = self._assess_data_quality(df, schema)
        return quality_assessment["overall_score"]
    
    def _calculate_processing_time(self, processing_log: List[Dict]) -> str:
        """Calculate total processing time"""
        if len(processing_log) < 2:
            return "< 1 minute"
        
        try:
            start_time = datetime.fromisoformat(processing_log[0]["timestamp"])
            end_time = datetime.fromisoformat(processing_log[-1]["timestamp"])
            duration = end_time - start_time
            return f"{duration.total_seconds():.1f} seconds"
        except:
            return "Unknown"
    
    def _count_data_type_issues(self, df: pd.DataFrame, schema: Dict[str, Any]) -> int:
        """Count data type inconsistencies"""
        # Placeholder implementation
        return 0
    
    def _count_format_issues(self, df: pd.DataFrame, schema: Dict[str, Any]) -> int:
        """Count format inconsistencies"""
        # Placeholder implementation
        return 0
    
    def _analyze_missing_values(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze missing value patterns"""
        missing_by_col = df.isnull().sum()
        return {
            "columns_with_missing": missing_by_col[missing_by_col > 0].to_dict(),
            "total_missing": int(missing_by_col.sum()),
            "missing_percentage": round((missing_by_col.sum() / (len(df) * len(df.columns))) * 100, 2)
        }
    
    def _analyze_outliers(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze potential outliers"""
        # Placeholder implementation
        return {"detected_outliers": 0, "methods_used": []}
    
    def _check_consistency(self, df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Check data consistency"""
        return {
            "duplicate_rows": int(df.duplicated().sum()),
            "consistency_score": 85  # Placeholder
        }
    
    def _generate_quality_recommendations(self, df: pd.DataFrame, schema: Dict[str, Any]) -> List[str]:
        """Generate quality-specific recommendations"""
        return self._generate_recommendations(df, schema, [])
    
    async def generate_preview(self, df: pd.DataFrame, schema: Dict[str, Any], 
                             processing_log: List[Dict], report_type: str) -> Dict[str, Any]:
        """Generate report preview"""
        preview = {
            "report_type": report_type,
            "sections": [],
            "estimated_size": "2-5 MB",
            "generation_time": "10-30 seconds"
        }
        
        if report_type == "comprehensive":
            preview["sections"] = [
                "Dataset Overview", "Processing Summary", "Data Quality Assessment",
                "Column Analysis", "Visualizations", "Recommendations"
            ]
        elif report_type == "summary":
            preview["sections"] = [
                "Dataset Overview", "Key Metrics", "Quality Score", "Processing Summary"
            ]
        elif report_type == "diagnostic":
            preview["sections"] = [
                "Quality Assessment", "Missing Values Analysis", "Outlier Analysis",
                "Consistency Checks", "Diagnostic Charts"
            ]
        
        return preview
    
    async def create_custom_template(self, template_config: Dict[str, Any]) -> str:
        """Create custom report template"""
        # Placeholder implementation
        template_path = os.path.join(self.template_dir, f"custom_{uuid.uuid4().hex[:8]}.html")
        
        # Would implement custom template creation logic here
        with open(template_path, 'w') as f:
            f.write(self._get_base_html_template())
        
        return template_path

# Survey Data Preprocessor

## AI-Augmented Data Preprocessing for Statistical Agencies

This application provides an automated, intelligent solution for preprocessing survey datasets with minimal manual intervention. Built for **Statathon 2025 Problem Statement #4**.

### Features

- **Automated Data Upload & Schema Detection**
  - Support for CSV and Excel files
  - Intelligent column type detection
  - Data quality assessment

- **AI-Powered Data Cleaning**
  - Automated missing value imputation
  - Outlier detection and handling
  - Data validation and quality scoring

- **Survey Weight Application**
  - Design weight detection and application
  - Post-stratification weighting
  - Effective sample size calculation

- **Comprehensive Reporting**
  - Detailed preprocessing reports
  - Data quality metrics
  - Statistical summaries with visualizations

### Quick Start

#### Prerequisites
- Python 3.8 or higher
- pip package manager

#### Running the Application

1. **Windows Users** - Simply double-click `start.bat`

2. **Manual Setup**:
   ```bash
   # Install dependencies
   pip install -r requirements.txt
   
   # Start the application
   cd backend
   python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

3. **Access the Application**:
   - Open your web browser
   - Navigate to: `http://localhost:8000`

### Usage Guide

#### Step 1: Upload Dataset
- Select your CSV or Excel file
- Optionally upload a schema file for column definitions
- Review the automatic data analysis

#### Step 2: Schema Review
- Examine detected column types and roles
- Review data preview and quality metrics
- Proceed to cleaning recommendations

#### Step 3: Data Cleaning
- Review AI-generated cleaning recommendations
- Apply automatic cleaning or customize settings
- Preview cleaning results before application

#### Step 4: Survey Weights
- Review detected weight columns
- Select weighting method (design weights, equal weights, etc.)
- Apply weights and review effectiveness

#### Step 5: Generate Report
- Choose report type and output format
- Include visualizations and raw data as needed
- Download comprehensive preprocessing report

### Technical Architecture

#### Backend (FastAPI)
```
backend/
├── main.py              # Application entry point
├── routers/             # API endpoints
│   ├── upload.py        # File upload handling
│   ├── clean.py         # Data cleaning operations
│   ├── weights.py       # Weight application
│   ├── report.py        # Report generation
│   └── diagnostics.py   # Data analysis
├── services/            # Core processing logic
│   ├── imputation.py    # Missing value handling
│   ├── outliers.py      # Outlier detection
│   ├── validation.py    # Data validation
│   └── weights.py       # Weight calculations
└── utils/               # Utility functions
    ├── file_handler.py  # File processing
    ├── schema_handler.py# Schema management
    └── reports.py       # Report generation
```

#### Frontend (HTML/CSS/JavaScript)
```
frontend/
├── index.html           # Main application interface
├── styles.css           # Black & white theme styling
└── app.js              # Application logic and API communication
```

### API Endpoints

- `POST /api/v1/upload` - Upload dataset and schema files
- `GET /api/v1/clean/suggestions/{session_id}` - Get cleaning recommendations
- `POST /api/v1/clean` - Apply data cleaning
- `POST /api/v1/weights/apply` - Apply survey weights
- `POST /api/v1/report/generate` - Generate preprocessing report

### Data Processing Features

#### Missing Value Imputation
- Mean/Median imputation for numerical data
- Mode imputation for categorical data
- K-Nearest Neighbors (KNN) imputation
- Forward/backward fill for time series

#### Outlier Detection
- Interquartile Range (IQR) method
- Z-score analysis
- Isolation Forest algorithm
- Robust statistical methods

#### Survey Weighting
- Design weight application
- Post-stratification adjustment
- Raking (iterative proportional fitting)
- Effective sample size calculation

### Configuration

The application uses intelligent defaults but can be configured:

- **Data Type Detection**: Automatic with manual override
- **Missing Value Threshold**: Configurable per column
- **Outlier Sensitivity**: Adjustable detection parameters
- **Weight Application**: Multiple methods available

### Output Formats

- **HTML Reports**: Interactive web-based reports
- **PDF Reports**: Publication-ready documents  
- **Excel Files**: Processed data with metadata
- **JSON Metadata**: Machine-readable processing logs

### Troubleshooting

#### Common Issues

1. **Port 8000 already in use**:
   ```bash
   # Use a different port
   python -m uvicorn main:app --port 8001
   ```

2. **Missing dependencies**:
   ```bash
   pip install -r requirements.txt --upgrade
   ```

3. **File upload errors**:
   - Ensure file is valid CSV or Excel format
   - Check file size limitations
   - Verify file permissions

#### Error Handling
- Comprehensive error messages
- Automatic recovery suggestions
- Session state preservation
- Detailed logging for debugging

### Development

#### Project Structure
The application follows a modular architecture with clear separation of concerns:

- **Routers**: Handle HTTP requests and responses
- **Services**: Implement core business logic
- **Utilities**: Provide reusable functionality
- **Frontend**: Minimal, accessible user interface

#### Key Technologies
- **Backend**: FastAPI, Pandas, Scikit-learn, Statsmodels
- **Frontend**: Vanilla JavaScript, CSS Grid, HTML5
- **Visualization**: Matplotlib, Seaborn
- **Data Processing**: NumPy, Pandas, OpenPyXL

### License

This project is developed for educational purposes as part of Statathon 2025.

### Support

For issues or questions:
1. Check the troubleshooting section
2. Review error messages in the browser console
3. Check the terminal output for detailed logs

---

**Statathon 2025 - Problem Statement #4**
*Building intelligent tools for statistical agencies to improve data quality and reduce manual preprocessing overhead.*

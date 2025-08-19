@echo off
echo Starting Survey Data Preprocessor...
echo.

echo Checking Python installation...
python --version
if errorlevel 1 (
    echo Python is not installed or not in PATH
    pause
    exit /b 1
)

echo.
echo Installing required packages...
cd /d "%~dp0"
pip install -r requirements.txt

echo.
echo Starting FastAPI server...
echo The application will be available at: http://localhost:8000
echo.

cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

"""
AI-Augmented Survey Data Preprocessing App
Main FastAPI application entry point
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import uvicorn
import os

from routers import upload, clean, weights, report, diagnostics

# Initialize FastAPI app
app = FastAPI(
    title="Survey Data Preprocessor",
    description="AI-Augmented Survey Data Preprocessing for Statistical Agencies",
    version="1.0.0"
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for frontend
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

# Include API routers
app.include_router(upload.router, prefix="/api/v1", tags=["upload"])
app.include_router(clean.router, prefix="/api/v1", tags=["cleaning"])
app.include_router(weights.router, prefix="/api/v1", tags=["weights"])
app.include_router(report.router, prefix="/api/v1", tags=["reports"])
app.include_router(diagnostics.router, prefix="/api/v1", tags=["diagnostics"])

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main application page"""
    try:
        with open(os.path.join(frontend_path, "index.html"), "r") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse("""
        <html>
            <head><title>Survey Data Preprocessor</title></head>
            <body>
                <h1>Survey Data Preprocessor API</h1>
                <p>Backend is running. Frontend files not found.</p>
                <p>API Documentation: <a href="/docs">/docs</a></p>
            </body>
        </html>
        """)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "Survey Data Preprocessor is running"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

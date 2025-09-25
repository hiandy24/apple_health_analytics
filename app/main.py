from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import os
import sys
from pathlib import Path

# Add project root directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from app.api.routes import router
from app.config import OUTPUT_DIR

app = FastAPI(
    title="Apple Health Analytics Backend",
    description="Backend API for uploading, analyzing, and visualizing Apple Health data",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Include API routes
app.include_router(router, prefix="/api")

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

@app.get("/", summary="Root Path")
async def root():
    return {"message": "Apple Health Analytics Backend API"}

@app.get("/health", summary="Health Check")
async def health_check():
    return {"status": "healthy"}
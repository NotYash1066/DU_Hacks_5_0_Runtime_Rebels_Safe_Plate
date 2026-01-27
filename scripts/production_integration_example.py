#!/usr/bin/env python3
"""
Production Integration Example for Ingredient Inference Module

This example demonstrates how to integrate the Ingredient Inference Module
into production environments using FastAPI for high-performance web APIs.

Features demonstrated:
- FastAPI integration with async/await support
- Batch processing for production loads
- Memory management and resource optimization
- Error handling and logging for production environments
- Health checks and monitoring endpoints
- Rate limiting and request validation
- Deployment best practices and optimization tips
- Docker containerization example
- Load balancing considerations

Requirements:
- fastapi
- uvicorn
- python-multipart (for file uploads)
- ingredient_inference.py module
- ingredient_model.pth and ingredient_vocab.json

Author: SafePlate Team
Version: 1.0.0
"""

import asyncio
import logging
import os
import time
import traceback
from contextlib import asynccontextmanager
from typing import List, Dict, Any, Optional, Union
import tempfile
import shutil
from pathlib import Path

# FastAPI and related imports
try:
    from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Depends
    from fastapi.responses import JSONResponse
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.middleware.trustedhost import TrustedHostMiddleware
    from pydantic import BaseModel, Field, validator
    import uvicorn
    FASTAPI_AVAILABLE = True
except ImportError as e:
    FASTAPI_AVAILABLE = False
    FASTAPI_IMPORT_ERROR = str(e)

# Import ingredient inference module
try:
    from ingredient_inference import IngredientModel, get_module_info, check_dependencies
    INGREDIENT_MODULE_AVAILABLE = True
except ImportError as e:
    INGREDIENT_MODULE_AVAILABLE = False
    INGREDIENT_MODULE_ERROR = str(e)

# Configure logging for production
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ingredient_api.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Global model instance (loaded once at startup)
model_instance: Optional[IngredientModel] = None

# Configuration
class Config:
    """Production configuration settings."""
    
    # Model file paths
    MODEL_PATH = os.getenv('MODEL_PATH', './ingredient_model.pth')
    VOCAB_PATH = os.getenv('VOCAB_PATH', './ingredient_vocab.json')
    
    # Device configuration
    DEVICE = os.getenv('DEVICE', None)  # None for auto-detect
    
    # API configuration
    MAX_FILE_SIZE = int(os.getenv('MAX_FILE_SIZE', 10 * 1024 * 1024))  # 10MB
    MAX_BATCH_SIZE = int(os.getenv('MAX_BATCH_SIZE', 32))
    DEFAULT_TOP_K = int(os.getenv('DEFAULT_TOP_K', 10))
    DEFAULT_THRESHOLD = float(os.getenv('DEFAULT_THRESHOLD', 0.05))
    
    # Performance settings
    ENABLE_BATCH_PROCESSING = os.getenv('ENABLE_BATCH_PROCESSING', 'true').lower() == 'true'
    CLEANUP_TEMP_FILES = os.getenv('CLEANUP_TEMP_FILES', 'true').lower() == 'true'
    
    # Security settings
    ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', '*').split(',')
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',')
    
    # Monitoring
    ENABLE_METRICS = os.getenv('ENABLE_METRICS', 'true').lower() == 'true'


# Pydantic models for request/response validation
class PredictionRequest(BaseModel):
    """Request model for single image prediction."""
    top_k: int = Field(default=Config.DEFAULT_TOP_K, ge=1, le=50, description="Maximum number of predictions to return")
    threshold: float = Field(default=Config.DEFAULT_THRESHOLD, ge=0.0, le=1.0, description="Minimum confidence threshold")
    
    @validator('top_k')
    def validate_top_k(cls, v):
        if v <= 0 or v > 50:
            raise ValueError('top_k must be between 1 and 50')
        return v
    
    @validator('threshold')
    def validate_threshold(cls, v):
        if v < 0.0 or v > 1.0:
            raise ValueError('threshold must be between 0.0 and 1.0')
        return v


class BatchPredictionRequest(BaseModel):
    """Request model for batch image prediction."""
    top_k: int = Field(default=Config.DEFAULT_TOP_K, ge=1, le=50)
    threshold: float = Field(default=Config.DEFAULT_THRESHOLD, ge=0.0, le=1.0)
    batch_size: int = Field(default=16, ge=1, le=Config.MAX_BATCH_SIZE, description="Batch processing size")
    
    @validator('batch_size')
    def validate_batch_size(cls, v):
        if v <= 0 or v > Config.MAX_BATCH_SIZE:
            raise ValueError(f'batch_size must be between 1 and {Config.MAX_BATCH_SIZE}')
        return v


class IngredientPrediction(BaseModel):
    """Model for individual ingredient prediction."""
    ingredient: str = Field(description="Ingredient name")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score between 0 and 1")


class PredictionResponse(BaseModel):
    """Response model for single image prediction."""
    success: bool = Field(description="Whether prediction was successful")
    predictions: List[IngredientPrediction] = Field(description="List of ingredient predictions")
    processing_time: float = Field(description="Processing time in seconds")
    image_info: Dict[str, Any] = Field(description="Information about the processed image")
    model_info: Dict[str, str] = Field(description="Model configuration used")


class BatchPredictionResponse(BaseModel):
    """Response model for batch image prediction."""
    success: bool = Field(description="Whether batch prediction was successful")
    results: List[PredictionResponse] = Field(description="Prediction results for each image")
    total_processing_time: float = Field(description="Total batch processing time in seconds")
    batch_info: Dict[str, Any] = Field(description="Batch processing statistics")


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str = Field(description="Service status")
    model_loaded: bool = Field(description="Whether model is loaded and ready")
    device: str = Field(description="Device being used for inference")
    uptime: float = Field(description="Service uptime in seconds")
    memory_usage: Dict[str, float] = Field(description="Memory usage statistics")


class ErrorResponse(BaseModel):
    """Response model for errors."""
    success: bool = Field(default=False)
    error: str = Field(description="Error message")
    error_type: str = Field(description="Type of error")
    timestamp: float = Field(description="Error timestamp")


# Utility functions
def get_memory_usage() -> Dict[str, float]:
    """Get current memory usage statistics."""
    try:
        import psutil
        process = psutil.Process()
        memory_info = {
            'ram_mb': process.memory_info().rss / 1024 / 1024,
            'ram_percent': process.memory_percent()
        }
        
        # Add GPU memory if available
        try:
            import torch
            if torch.cuda.is_available():
                memory_info['gpu_allocated_mb'] = torch.cuda.memory_allocated() / 1024 / 1024
                memory_info['gpu_reserved_mb'] = torch.cuda.memory_reserved() / 1024 / 1024
        except ImportError:
            pass
        
        return memory_info
    except ImportError:
        return {'ram_mb': 0.0, 'ram_percent': 0.0}


def cleanup_temp_file(file_path: str) -> None:
    """Safely clean up temporary files."""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.debug(f"Cleaned up temporary file: {file_path}")
    except Exception as e:
        logger.warning(f"Failed to clean up temporary file {file_path}: {e}")


async def save_upload_file(upload_file: UploadFile) -> str:
    """Save uploaded file to temporary location."""
    # Validate file size
    content = await upload_file.read()
    if len(content) > Config.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {Config.MAX_FILE_SIZE / 1024 / 1024:.1f}MB"
        )
    
    # Validate file type
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
    file_ext = Path(upload_file.filename).suffix.lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_ext}. Allowed: {', '.join(allowed_extensions)}"
        )
    
    # Save to temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as temp_file:
        temp_file.write(content)
        temp_path = temp_file.name
    
    logger.debug(f"Saved uploaded file to: {temp_path}")
    return temp_path


def get_model_dependency() -> IngredientModel:
    """Dependency to get the global model instance."""
    if model_instance is None:
        raise HTTPException(
            status_code=503,
            detail="Model not loaded. Service is not ready."
        )
    return model_instance


# Application lifecycle management
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle - startup and shutdown."""
    global model_instance
    
    # Startup
    logger.info("Starting Ingredient Inference API...")
    
    # Check dependencies
    if not FASTAPI_AVAILABLE:
        logger.error(f"FastAPI not available: {FASTAPI_IMPORT_ERROR}")
        raise RuntimeError("FastAPI dependencies not installed")
    
    if not INGREDIENT_MODULE_AVAILABLE:
        logger.error(f"Ingredient module not available: {INGREDIENT_MODULE_ERROR}")
        raise RuntimeError("Ingredient inference module not available")
    
    try:
        check_dependencies()
        logger.info("All dependencies are available")
    except ImportError as e:
        logger.error(f"Dependency check failed: {e}")
        raise RuntimeError(f"Missing dependencies: {e}")
    
    # Load model
    try:
        logger.info("Loading ingredient inference model...")
        start_time = time.time()
        
        model_instance = IngredientModel(
            model_path=Config.MODEL_PATH,
            vocab_path=Config.VOCAB_PATH,
            device=Config.DEVICE
        )
        
        load_time = time.time() - start_time
        model_info = model_instance.get_model_info()
        
        logger.info(f"Model loaded successfully in {load_time:.2f} seconds")
        logger.info(f"Device: {model_info['actual_device']}")
        logger.info(f"Ingredients: {model_info['num_ingredients']}")
        logger.info(f"Multilingual: {model_info['multilingual_support']}")
        
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        logger.error(traceback.format_exc())
        raise RuntimeError(f"Model loading failed: {e}")
    
    # Record startup time
    app.state.startup_time = time.time()
    logger.info("Ingredient Inference API started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Ingredient Inference API...")
    model_instance = None
    logger.info("Shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="Ingredient Inference API",
    description="Production-ready API for automated ingredient classification from food product images",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

if Config.ALLOWED_HOSTS != ['*']:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=Config.ALLOWED_HOSTS
    )

# Initialize startup time
app.state.startup_time = time.time()


# API Endpoints
@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint with API information."""
    return {
        "service": "Ingredient Inference API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for monitoring and load balancers."""
    uptime = time.time() - app.state.startup_time
    memory_usage = get_memory_usage()
    
    model_loaded = model_instance is not None and model_instance.is_initialized()
    device = "unknown"
    
    if model_loaded:
        try:
            model_info = model_instance.get_model_info()
            device = model_info['actual_device']
        except Exception as e:
            logger.warning(f"Failed to get model info in health check: {e}")
    
    return HealthResponse(
        status="healthy" if model_loaded else "unhealthy",
        model_loaded=model_loaded,
        device=device,
        uptime=uptime,
        memory_usage=memory_usage
    )


@app.get("/info", response_model=Dict[str, Any])
async def get_info(model: IngredientModel = Depends(get_model_dependency)):
    """Get detailed information about the model and service configuration."""
    try:
        model_info = model.get_model_info()
        module_info = get_module_info()
        
        return {
            "service_info": {
                "name": "Ingredient Inference API",
                "version": "1.0.0",
                "uptime": time.time() - app.state.startup_time,
                "memory_usage": get_memory_usage()
            },
            "model_info": model_info,
            "module_info": module_info,
            "configuration": {
                "max_file_size_mb": Config.MAX_FILE_SIZE / 1024 / 1024,
                "max_batch_size": Config.MAX_BATCH_SIZE,
                "default_top_k": Config.DEFAULT_TOP_K,
                "default_threshold": Config.DEFAULT_THRESHOLD,
                "batch_processing_enabled": Config.ENABLE_BATCH_PROCESSING
            }
        }
    except Exception as e:
        logger.error(f"Failed to get service info: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get service info: {str(e)}")


@app.post("/predict", response_model=PredictionResponse)
async def predict_ingredients(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Image file to analyze"),
    top_k: int = Config.DEFAULT_TOP_K,
    threshold: float = Config.DEFAULT_THRESHOLD,
    model: IngredientModel = Depends(get_model_dependency)
):
    """
    Predict ingredients from a single uploaded image.
    
    - **file**: Image file (JPG, PNG, BMP, TIFF)
    - **top_k**: Maximum number of predictions to return (1-50)
    - **threshold**: Minimum confidence threshold (0.0-1.0)
    """
    start_time = time.time()
    temp_file_path = None
    
    try:
        # Validate request parameters
        request = PredictionRequest(top_k=top_k, threshold=threshold)
        
        # Save uploaded file
        temp_file_path = await save_upload_file(file)
        
        # Get image info
        try:
            from PIL import Image
            with Image.open(temp_file_path) as img:
                image_info = {
                    "filename": file.filename,
                    "size": img.size,
                    "mode": img.mode,
                    "format": img.format,
                    "file_size_kb": len(await file.read()) / 1024
                }
        except Exception as e:
            logger.warning(f"Failed to get image info: {e}")
            image_info = {"filename": file.filename, "error": str(e)}
        
        # Make prediction
        predictions = model.predict_from_image(
            image_path=temp_file_path,
            top_k=request.top_k,
            threshold=request.threshold
        )
        
        processing_time = time.time() - start_time
        
        # Convert predictions to response format
        prediction_objects = [
            IngredientPrediction(ingredient=ingredient, confidence=confidence)
            for ingredient, confidence in predictions
        ]
        
        # Get model info for response
        model_info = {
            "device": model.get_model_info()['actual_device'],
            "num_ingredients": str(model.get_model_info()['num_ingredients']),
            "backbone": model.get_model_info()['backbone']
        }
        
        # Schedule cleanup
        if Config.CLEANUP_TEMP_FILES and temp_file_path:
            background_tasks.add_task(cleanup_temp_file, temp_file_path)
        
        logger.info(f"Prediction completed: {len(predictions)} ingredients in {processing_time:.3f}s")
        
        return PredictionResponse(
            success=True,
            predictions=prediction_objects,
            processing_time=processing_time,
            image_info=image_info,
            model_info=model_info
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        if temp_file_path:
            background_tasks.add_task(cleanup_temp_file, temp_file_path)
        raise
    except Exception as e:
        # Handle unexpected errors
        if temp_file_path:
            background_tasks.add_task(cleanup_temp_file, temp_file_path)
        
        logger.error(f"Prediction failed: {e}")
        logger.error(traceback.format_exc())
        
        raise HTTPException(
            status_code=500,
            detail=f"Prediction failed: {str(e)}"
        )


@app.post("/predict/batch", response_model=BatchPredictionResponse)
async def predict_ingredients_batch(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(..., description="List of image files to analyze"),
    top_k: int = Config.DEFAULT_TOP_K,
    threshold: float = Config.DEFAULT_THRESHOLD,
    batch_size: int = 16,
    model: IngredientModel = Depends(get_model_dependency)
):
    """
    Predict ingredients from multiple uploaded images using batch processing.
    
    - **files**: List of image files (JPG, PNG, BMP, TIFF)
    - **top_k**: Maximum number of predictions per image (1-50)
    - **threshold**: Minimum confidence threshold (0.0-1.0)
    - **batch_size**: Batch processing size (1-32)
    """
    if not Config.ENABLE_BATCH_PROCESSING:
        raise HTTPException(
            status_code=403,
            detail="Batch processing is disabled in this deployment"
        )
    
    start_time = time.time()
    temp_file_paths = []
    
    try:
        # Validate request parameters
        request = BatchPredictionRequest(top_k=top_k, threshold=threshold, batch_size=batch_size)
        
        # Validate number of files
        if len(files) > Config.MAX_BATCH_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"Too many files. Maximum batch size: {Config.MAX_BATCH_SIZE}"
            )
        
        if len(files) == 0:
            raise HTTPException(
                status_code=400,
                detail="No files provided"
            )
        
        # Save all uploaded files
        logger.info(f"Processing batch of {len(files)} images")
        for file in files:
            temp_path = await save_upload_file(file)
            temp_file_paths.append(temp_path)
        
        # Perform batch prediction
        batch_predictions = model.predict_batch(
            image_paths=temp_file_paths,
            top_k=request.top_k,
            threshold=request.threshold,
            batch_size=request.batch_size
        )
        
        processing_time = time.time() - start_time
        
        # Create response for each image
        results = []
        for i, (file, predictions) in enumerate(zip(files, batch_predictions)):
            # Get image info
            try:
                from PIL import Image
                with Image.open(temp_file_paths[i]) as img:
                    image_info = {
                        "filename": file.filename,
                        "size": img.size,
                        "mode": img.mode,
                        "format": img.format
                    }
            except Exception as e:
                image_info = {"filename": file.filename, "error": str(e)}
            
            # Convert predictions
            prediction_objects = [
                IngredientPrediction(ingredient=ingredient, confidence=confidence)
                for ingredient, confidence in predictions
            ]
            
            # Model info
            model_info = {
                "device": model.get_model_info()['actual_device'],
                "num_ingredients": str(model.get_model_info()['num_ingredients']),
                "backbone": model.get_model_info()['backbone']
            }
            
            results.append(PredictionResponse(
                success=True,
                predictions=prediction_objects,
                processing_time=processing_time / len(files),  # Approximate per-image time
                image_info=image_info,
                model_info=model_info
            ))
        
        # Batch statistics
        total_predictions = sum(len(result.predictions) for result in results)
        successful_images = sum(1 for result in results if result.predictions)
        
        batch_info = {
            "total_images": len(files),
            "successful_images": successful_images,
            "failed_images": len(files) - successful_images,
            "total_predictions": total_predictions,
            "average_predictions_per_image": total_predictions / len(files) if files else 0,
            "average_time_per_image": processing_time / len(files) if files else 0,
            "batch_size_used": request.batch_size
        }
        
        # Schedule cleanup
        if Config.CLEANUP_TEMP_FILES:
            for temp_path in temp_file_paths:
                background_tasks.add_task(cleanup_temp_file, temp_path)
        
        logger.info(f"Batch prediction completed: {len(files)} images, {total_predictions} total predictions in {processing_time:.3f}s")
        
        return BatchPredictionResponse(
            success=True,
            results=results,
            total_processing_time=processing_time,
            batch_info=batch_info
        )
        
    except HTTPException:
        # Clean up temp files on HTTP errors
        if Config.CLEANUP_TEMP_FILES:
            for temp_path in temp_file_paths:
                background_tasks.add_task(cleanup_temp_file, temp_path)
        raise
    except Exception as e:
        # Clean up temp files on unexpected errors
        if Config.CLEANUP_TEMP_FILES:
            for temp_path in temp_file_paths:
                background_tasks.add_task(cleanup_temp_file, temp_path)
        
        logger.error(f"Batch prediction failed: {e}")
        logger.error(traceback.format_exc())
        
        raise HTTPException(
            status_code=500,
            detail=f"Batch prediction failed: {str(e)}"
        )


@app.get("/metrics", response_model=Dict[str, Any])
async def get_metrics():
    """Get service metrics for monitoring."""
    if not Config.ENABLE_METRICS:
        raise HTTPException(status_code=404, detail="Metrics endpoint disabled")
    
    uptime = time.time() - app.state.startup_time
    memory_usage = get_memory_usage()
    
    return {
        "uptime_seconds": uptime,
        "memory_usage": memory_usage,
        "model_loaded": model_instance is not None and model_instance.is_initialized(),
        "configuration": {
            "max_file_size_mb": Config.MAX_FILE_SIZE / 1024 / 1024,
            "max_batch_size": Config.MAX_BATCH_SIZE,
            "batch_processing_enabled": Config.ENABLE_BATCH_PROCESSING
        }
    }


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions with structured error responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.detail,
            error_type="HTTPException",
            timestamp=time.time()
        ).dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle unexpected exceptions."""
    logger.error(f"Unhandled exception: {exc}")
    logger.error(traceback.format_exc())
    
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal server error",
            error_type=type(exc).__name__,
            timestamp=time.time()
        ).dict()
    )


# Production deployment utilities
def create_production_app():
    """Create production-configured FastAPI app."""
    # Additional production configurations can be added here
    return app


# Docker and deployment examples
DOCKERFILE_CONTENT = '''
# Dockerfile for Ingredient Inference API
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    gcc \\
    g++ \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \\
    CMD curl -f http://localhost:8000/health || exit 1

# Run application
CMD ["uvicorn", "production_integration_example:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
'''

DOCKER_COMPOSE_CONTENT = '''
# docker-compose.yml for Ingredient Inference API
version: '3.8'

services:
  ingredient-api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - MODEL_PATH=/app/models/ingredient_model.pth
      - VOCAB_PATH=/app/models/ingredient_vocab.json
      - DEVICE=cuda  # or cpu
      - MAX_FILE_SIZE=10485760  # 10MB
      - MAX_BATCH_SIZE=32
      - ENABLE_BATCH_PROCESSING=true
      - CORS_ORIGINS=*
      - LOG_LEVEL=INFO
    volumes:
      - ./models:/app/models:ro
      - ./logs:/app/logs
    restart: unless-stopped
    deploy:
      resources:
        limits:
          memory: 4G
        reservations:
          memory: 2G
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - ingredient-api
    restart: unless-stopped
'''

NGINX_CONFIG_CONTENT = '''
# nginx.conf for load balancing and SSL termination
events {
    worker_connections 1024;
}

http {
    upstream ingredient_api {
        server ingredient-api:8000;
        # Add more servers for load balancing:
        # server ingredient-api-2:8000;
        # server ingredient-api-3:8000;
    }

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;

    server {
        listen 80;
        server_name your-domain.com;
        
        # Redirect HTTP to HTTPS
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name your-domain.com;

        # SSL configuration
        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers HIGH:!aNULL:!MD5;

        # File upload limits
        client_max_body_size 10M;

        # API endpoints
        location / {
            limit_req zone=api burst=20 nodelay;
            
            proxy_pass http://ingredient_api;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # Timeouts
            proxy_connect_timeout 60s;
            proxy_send_timeout 60s;
            proxy_read_timeout 60s;
        }

        # Health check endpoint (no rate limiting)
        location /health {
            proxy_pass http://ingredient_api;
            proxy_set_header Host $host;
        }
    }
}
'''

REQUIREMENTS_TXT_CONTENT = '''
# requirements.txt for production deployment
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-multipart==0.0.6
pydantic==2.5.0
torch==2.1.0
torchvision==0.16.0
Pillow==10.1.0
numpy==1.24.3
psutil==5.9.6
'''

KUBERNETES_DEPLOYMENT_CONTENT = '''
# kubernetes-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ingredient-inference-api
  labels:
    app: ingredient-inference-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ingredient-inference-api
  template:
    metadata:
      labels:
        app: ingredient-inference-api
    spec:
      containers:
      - name: api
        image: your-registry/ingredient-inference-api:latest
        ports:
        - containerPort: 8000
        env:
        - name: MODEL_PATH
          value: "/app/models/ingredient_model.pth"
        - name: VOCAB_PATH
          value: "/app/models/ingredient_vocab.json"
        - name: DEVICE
          value: "cpu"  # Use "cuda" if GPU nodes available
        - name: MAX_BATCH_SIZE
          value: "16"
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        volumeMounts:
        - name: model-storage
          mountPath: /app/models
          readOnly: true
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 60
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
      volumes:
      - name: model-storage
        persistentVolumeClaim:
          claimName: model-pvc

---
apiVersion: v1
kind: Service
metadata:
  name: ingredient-inference-service
spec:
  selector:
    app: ingredient-inference-api
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer

---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: ingredient-inference-ingress
  annotations:
    nginx.ingress.kubernetes.io/proxy-body-size: "10m"
    nginx.ingress.kubernetes.io/rate-limit: "10"
spec:
  tls:
  - hosts:
    - your-domain.com
    secretName: tls-secret
  rules:
  - host: your-domain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: ingredient-inference-service
            port:
              number: 80
'''


def save_deployment_files():
    """Save deployment configuration files."""
    files_to_save = {
        'Dockerfile': DOCKERFILE_CONTENT,
        'docker-compose.yml': DOCKER_COMPOSE_CONTENT,
        'nginx.conf': NGINX_CONFIG_CONTENT,
        'requirements.txt': REQUIREMENTS_TXT_CONTENT,
        'kubernetes-deployment.yaml': KUBERNETES_DEPLOYMENT_CONTENT
    }
    
    deployment_dir = Path('deployment')
    deployment_dir.mkdir(exist_ok=True)
    
    for filename, content in files_to_save.items():
        file_path = deployment_dir / filename
        with open(file_path, 'w') as f:
            f.write(content.strip())
        print(f"Created: {file_path}")
    
    print(f"\nDeployment files created in '{deployment_dir}' directory")
    print("Customize these files according to your deployment requirements.")


# Main execution
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Ingredient Inference API")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--workers", type=int, default=1, help="Number of worker processes")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    parser.add_argument("--create-deployment-files", action="store_true", 
                       help="Create deployment configuration files")
    
    args = parser.parse_args()
    
    if args.create_deployment_files:
        save_deployment_files()
        exit(0)
    
    # Check if required files exist
    if not os.path.exists(Config.MODEL_PATH):
        logger.error(f"Model file not found: {Config.MODEL_PATH}")
        print(f"Error: Model file not found at {Config.MODEL_PATH}")
        print("Please ensure ingredient_model.pth is available at the specified path.")
        exit(1)
    
    if not os.path.exists(Config.VOCAB_PATH):
        logger.error(f"Vocabulary file not found: {Config.VOCAB_PATH}")
        print(f"Error: Vocabulary file not found at {Config.VOCAB_PATH}")
        print("Please ensure ingredient_vocab.json is available at the specified path.")
        exit(1)
    
    # Run the server
    logger.info(f"Starting server on {args.host}:{args.port}")
    uvicorn.run(
        "production_integration_example:app",
        host=args.host,
        port=args.port,
        workers=args.workers,
        reload=args.reload,
        log_level="info"
    )
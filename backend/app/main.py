import logging
import os
import re
import sys

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.db import initialize_database
from app.models.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    HealthCheckResponse,
    HealthCheckService,
    Ingredient,
    OCRRequest,
    OCRResponse,
    UserPreferences,
)
from app.services.analysis_orchestrator import AnalysisOrchestrator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Safe Plate API", version="2.0.0")

allowed_origins = [
    "http://localhost:5173",
    "http://localhost:4173",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:4173",
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = AnalysisOrchestrator()


async def _run(handler, *args):
    if os.getenv("PYTEST_CURRENT_TEST") or os.getenv("SAFE_PLATE_TESTING") == "1" or "pytest" in sys.modules:
        return handler(*args)
    return await run_in_threadpool(handler, *args)


@app.on_event("startup")
def on_startup():
    initialize_database()


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception in %s %s: %s", request.method, request.url, exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred. Please try again later.",
            "type": "internal_error",
        },
    )


@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze_ingredients(request: AnalysisRequest):
    try:
        return await _run(orchestrator.analyze, request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/ocr", response_model=OCRResponse)
async def extract_text_from_image(request: OCRRequest):
    if not request.image_base64:
        raise HTTPException(status_code=422, detail="image_base64 is required for OCR processing.")

    return await _run(orchestrator.extract_ocr_preview, request.image_base64)


@app.get("/api/ingredients/{ingredient}", response_model=Ingredient)
async def get_ingredient_info(ingredient: str):
    if not ingredient or not ingredient.strip():
        raise HTTPException(status_code=422, detail="A non-empty ingredient name is required.")

    return await _run(orchestrator.analyze_single_ingredient, ingredient.strip())


@app.get("/api/history", response_model=list[AnalysisResponse])
async def get_history():
    return await _run(orchestrator.get_history)


@app.get("/api/preferences", response_model=UserPreferences)
async def get_preferences():
    return await _run(orchestrator.get_preferences)


@app.put("/api/preferences", response_model=UserPreferences)
async def update_preferences(preferences: UserPreferences):
    return await _run(orchestrator.update_preferences, preferences)


@app.get("/")
async def root():
    return {"message": "Safe Plate API is running", "status": "healthy"}


@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    database_available = True
    database_detail = "SQLite persistence initialized."
    try:
        initialize_database()
    except Exception as exc:
        database_available = False
        database_detail = f"Database initialization failed: {exc}"

    ocr_available = orchestrator.ocr_service.tesseract_available
    model_available = orchestrator.ingredient_model_service.is_available()
    gemini_available = orchestrator.classifier.ai_service.is_service_available()
    db_available = len(orchestrator.classifier.db) > 0

    status = "healthy" if all([database_available, db_available, ocr_available, model_available, gemini_available]) else "degraded"

    return HealthCheckResponse(
        message="Safe Plate API is running",
        status=status,
        version="2.0.0",
        services={
            "database": HealthCheckService(available=database_available and db_available, detail=database_detail if database_available else database_detail),
            "ocr": HealthCheckService(
                available=ocr_available,
                detail="Tesseract OCR available." if ocr_available else "Tesseract OCR binary not found.",
            ),
            "model": HealthCheckService(
                available=model_available,
                detail="ResNet50 ingredient model loaded." if model_available else "Ingredient model unavailable.",
            ),
            "gemini": HealthCheckService(
                available=gemini_available,
                detail="Gemini enrichment available." if gemini_available else "Gemini API unavailable or not configured.",
            ),
        },
    )


@app.get("/api/health", response_model=HealthCheckResponse)
async def api_health_check():
    return await health_check()

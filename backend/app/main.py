from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
from app.models.schemas import AnalysisRequest, AnalysisResponse, IngredientAnalysis, OCRRequest, OCRResponse
from app.services.analysis_orchestrator import AnalysisOrchestrator
from app.services.ingredient_classifier import IngredientClassifier
from app.services.ocr_service import OCRService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Safe-Plate API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
orchestrator = AnalysisOrchestrator()
ingredient_classifier = IngredientClassifier()
ocr_service = OCRService()

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception in {request.method} {request.url}: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred. Please try again later.",
            "type": "internal_error"
        }
    )

@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze_ingredients(request: AnalysisRequest):
    """
    Analyze ingredients for health impact, allergens, and dietary compatibility.
    
    Args:
        request: Analysis request containing ingredients or image data
        
    Returns:
        Complete analysis with health score, ingredient classifications, and warnings
    """
    try:
        logger.info(f"Starting analysis for request with {len(request.ingredients) if request.ingredients else 0} ingredients")
        
        # Validate request
        if not request.ingredients and not request.image_base64:
            raise HTTPException(
                status_code=400, 
                detail="Either ingredients list or image_base64 must be provided"
            )
        
        result = orchestrator.analyze(request)
        
        logger.info(f"Analysis completed successfully with {len(result.ingredients)} ingredients analyzed")
        return result
        
    except ValueError as e:
        logger.warning(f"Validation error in analysis: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Analysis failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail="Analysis failed. This might be due to an issue with ingredient processing or AI service. Please try again."
        )

@app.post("/api/ocr", response_model=OCRResponse)
async def extract_text_from_image(request: OCRRequest):
    """
    Extract text from an image using OCR.
    
    Args:
        request: OCR request containing base64 encoded image
        
    Returns:
        OCRResponse with extracted text, confidence, and parsed ingredients
    """
    try:
        logger.info("Starting OCR text extraction")
        
        if not request.image_base64:
            raise HTTPException(
                status_code=400,
                detail="image_base64 is required for OCR processing"
            )
        
        extracted_text, confidence = ocr_service.extract_text_with_confidence(request.image_base64)
        
        # Parse the extracted text into individual ingredients
        ingredients = orchestrator.parse_ingredient_text(extracted_text) if extracted_text else []
        
        logger.info(f"OCR completed with confidence {confidence:.2f}, extracted {len(ingredients)} ingredients")
        
        return OCRResponse(
            extracted_text=extracted_text,
            confidence=confidence,
            ingredients=ingredients
        )
        
    except ValueError as e:
        logger.warning(f"OCR validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        logger.error(f"OCR processing error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail="OCR processing failed. Please ensure the image is clear and contains readable text, then try again."
        )
    except Exception as e:
        logger.error(f"Unexpected OCR error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail="OCR processing encountered an unexpected error. Please try again with a different image."
        )

@app.get("/api/ingredients/{ingredient}", response_model=IngredientAnalysis)
async def get_ingredient_info(ingredient: str):
    """
    Get classification information for a single ingredient.
    
    Args:
        ingredient: The ingredient name to look up
        
    Returns:
        IngredientAnalysis with classification details
    """
    try:
        if not ingredient or not ingredient.strip():
            raise HTTPException(
                status_code=400,
                detail="Valid ingredient name is required"
            )
        
        logger.info(f"Looking up ingredient: {ingredient}")
        
        result = await ingredient_classifier.classify_ingredient(ingredient.strip())
        
        logger.info(f"Ingredient lookup completed for: {ingredient}")
        return result
        
    except ValueError as e:
        logger.warning(f"Ingredient lookup validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Ingredient lookup failed for '{ingredient}': {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to get information for ingredient '{ingredient}'. Please try again."
        )

@app.get("/api/history")
async def get_history():
    """
    Get analysis history for the current session.
    
    Returns:
        List of recent analysis results
    """
    try:
        logger.info("Retrieving analysis history")
        
        history = orchestrator.get_history()
        
        logger.info(f"Retrieved {len(history)} history entries")
        return history
        
    except Exception as e:
        logger.error(f"Failed to retrieve history: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail="Failed to load scan history. Please try again."
        )

@app.get("/")
async def root():
    """Health check endpoint."""
    return {"message": "Safe-Plate API is running", "status": "healthy"}

@app.get("/health")
async def health_check():
    """Detailed health check endpoint."""
    try:
        # Check if services are available
        services_status = {
            "ocr_service": ocr_service.tesseract_available,
            "ai_service": orchestrator.classifier.ai_service.is_service_available() if hasattr(orchestrator.classifier, 'ai_service') else False,
            "database": len(orchestrator.classifier.db) > 0 if hasattr(orchestrator.classifier, 'db') else False
        }
        
        return {
            "message": "Safe-Plate API is running",
            "status": "healthy",
            "services": services_status,
            "version": "1.0.0"
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return JSONResponse(
            status_code=503,
            content={
                "message": "Service partially unavailable",
                "status": "degraded",
                "error": str(e)
            }
        )

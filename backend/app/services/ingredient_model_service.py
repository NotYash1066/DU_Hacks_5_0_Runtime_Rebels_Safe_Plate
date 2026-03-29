"""
Ingredient Model Service

Service that wraps the IngredientModel to predict ingredients directly from images.
This service handles base64 image input and integrates with the backend architecture.
"""

import base64
import io
import logging
import os
import sys
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple

try:
    import torch
    from PIL import Image
    DEPENDENCIES_AVAILABLE = True
    IMPORT_ERROR = None
except ImportError as e:
    DEPENDENCIES_AVAILABLE = False
    IMPORT_ERROR = str(e)

logger = logging.getLogger(__name__)


class IngredientModelService:
    """Service for predicting ingredients from images using the trained ML model."""
    
    def __init__(self, model_path: Optional[str] = None, vocab_path: Optional[str] = None):
        """
        Initialize the ingredient model service.
        
        Args:
            model_path: Path to the model file (.pth). If None, uses default location.
            vocab_path: Path to the vocabulary file (.json). If None, uses default location.
        """
        self.model = None
        self.model_available = False

        if os.getenv("PYTEST_CURRENT_TEST") or os.getenv("SAFE_PLATE_TESTING") == "1" or "pytest" in sys.modules:
            logger.info("Skipping ingredient model initialization in test mode.")
            return
        
        if not DEPENDENCIES_AVAILABLE:
            error_msg = IMPORT_ERROR if IMPORT_ERROR else "Unknown import error"
            logger.warning(f"PyTorch or PIL not available: {error_msg}")
            logger.warning("Ingredient model service will not be available")
            return
        
        try:
            # Determine paths - try to find model files relative to project root
            project_root = Path(__file__).parent.parent.parent.parent
            ingredient_test_dir = project_root / "ingredient_test"
            
            if model_path is None:
                model_path = ingredient_test_dir / "ingredient_model.pth"
            else:
                model_path = Path(model_path)
            
            if vocab_path is None:
                vocab_path = ingredient_test_dir / "ingredient_vocab.json"
            else:
                vocab_path = Path(vocab_path)
            
            # Check if files exist
            if not model_path.exists():
                logger.warning(f"Model file not found at {model_path}")
                return
            
            if not vocab_path.exists():
                logger.warning(f"Vocab file not found at {vocab_path}")
                return
            
            # Import the IngredientModel
            sys.path.insert(0, str(ingredient_test_dir))
            from ingredient_inference import IngredientModel
            
            # Initialize the model
            device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model = IngredientModel(
                model_path=str(model_path),
                vocab_path=str(vocab_path),
                device=device
            )
            self.model_available = True
            logger.info(f"Ingredient model service initialized successfully on {device}")
            
        except Exception as e:
            logger.error(f"Failed to initialize ingredient model service: {str(e)}", exc_info=True)
            self.model_available = False
    
    def is_available(self) -> bool:
        """Check if the model service is available."""
        return self.model_available and self.model is not None
    
    def predict_from_base64(
        self, 
        image_base64: str, 
        top_k: int = 10, 
        threshold: float = 0.05
    ) -> List[Tuple[str, float]]:
        """
        Predict ingredients from a base64 encoded image.
        
        Args:
            image_base64: Base64 encoded image string (without data URI prefix)
            top_k: Maximum number of predictions to return
            threshold: Minimum confidence threshold for predictions
            
        Returns:
            List of tuples (ingredient_name, confidence_score) sorted by confidence
            
        Raises:
            RuntimeError: If model is not available or prediction fails
            ValueError: If image_base64 is invalid
        """
        if not self.is_available():
            raise RuntimeError("Ingredient model service is not available")
        
        if not image_base64:
            raise ValueError("image_base64 cannot be empty")
        
        try:
            # Decode base64 image
            image_data = base64.b64decode(image_base64)
            image = Image.open(io.BytesIO(image_data))
            
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Save to temporary file (required by the model's predict_from_image method)
            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_file:
                image.save(tmp_file.name, 'JPEG')
                tmp_path = tmp_file.name
            
            try:
                # Use the model to predict
                predictions = self.model.predict_from_image(
                    image_path=tmp_path,
                    top_k=top_k,
                    threshold=threshold
                )
                
                logger.info(f"Model predicted {len(predictions)} ingredients from image")
                return predictions
                
            finally:
                # Clean up temporary file
                try:
                    os.unlink(tmp_path)
                except Exception as e:
                    logger.warning(f"Failed to delete temporary file {tmp_path}: {e}")
                    
        except Exception as e:
            logger.error(f"Failed to predict ingredients from base64 image: {str(e)}", exc_info=True)
            raise RuntimeError(f"Failed to predict ingredients from image: {str(e)}")
    
    def predict_ingredient_names(
        self, 
        image_base64: str, 
        top_k: int = 10, 
        threshold: float = 0.05
    ) -> List[str]:
        """
        Predict ingredient names from a base64 encoded image (returns only names, no confidence).
        
        Args:
            image_base64: Base64 encoded image string
            top_k: Maximum number of predictions to return
            threshold: Minimum confidence threshold for predictions
            
        Returns:
            List of ingredient names sorted by confidence
        """
        predictions = self.predict_from_base64(image_base64, top_k, threshold)
        return [ingredient for ingredient, _ in predictions]
